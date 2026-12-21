package com.nettarion.stride.oracle;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import net.minecraft.client.player.LocalPlayer;

import static com.nettarion.stride.oracle.CheckJump.Stone;
import static java.lang.Double.doubleToRawLongBits;

// Compare the motion bits and the tick that vanilla first stands on the goal.
final class CheckCourse {
    static void run(String binary, Path directory) throws Exception {
        int routes = 0, ticks = 0;
        var random = new Random(2641);
        var mouseRandom = new Random(3007);
        int mouseTicks = 0, mouseRoutes = 0;
        var exactRandom = new Random(5113);
        int exactTicks = 0, exactRoutes = 0;
        try (var files = Files.list(directory)) {
            for (var file : files.filter(p -> p.toString().endsWith(".course")).sorted().toList()) {
                var layout = Layout.read(file);
                var goal = layout.goal();
                var world = JumpWorld.create(layout.stones());
                if (file.getFileName().toString().equals("corner.course")) {
                    checkCorner(binary, file, world, goal);
                }
                int best = Integer.MAX_VALUE;
                for (String line : output(binary, file.toString(), "--grid", "--limit", "100000")) {
                    if (!line.startsWith("route ")) continue;
                    String[] fields = line.split(" ", -1);
                    String word = fields[6];
                    if (word.length() != Integer.parseInt(fields[1]) || word.length() >= best) throw new AssertionError(line);
                    best = word.length();
                    compare(binary, file, world, goal, word, true);
                    ticks += best;
                    routes++;
                }
                if (best == Integer.MAX_VALUE) throw new AssertionError("No route for " + file);

                int least = Integer.MAX_VALUE;
                for (String line : output(binary, file.toString())) {
                    if (!line.startsWith("route ")) continue;
                    String[] fields = line.split(" ");
                    int length = compareExact(binary, file, world, goal, fields[5], true);
                    if (length != Integer.parseInt(fields[1]) || length >= least) throw new AssertionError(line);
                    least = length;
                    exactTicks += length;
                    exactRoutes++;
                }
                if (least == Integer.MAX_VALUE) throw new AssertionError("No exact route for " + file);

                // Every legal key set, mostly in motion and often into walls.
                // Hold some choices so sprint, walking and coasting all build up.
                for (int trial = 0; trial < 24; trial++) {
                    var player = world.spawn();
                    var actions = new ArrayList<String>();
                    String held = "";
                    float yaw = 0;
                    for (int t = 0; t < 60; t++) {
                        if (t == 0 || exactRandom.nextInt(3) == 0) {
                            held = List.of("", "w", "s").get(exactRandom.nextInt(3))
                                    + List.of("", "a", "d").get(exactRandom.nextInt(3))
                                    + (exactRandom.nextBoolean() ? "r" : "");
                        }
                        if (exactRandom.nextInt(4) == 0) {
                            yaw = exactRandom.nextInt(4) == 0 ? 90 * exactRandom.nextInt(-4, 5)
                                    : exactRandom.nextFloat() * 720 - 360;
                        }
                        String keys = held + (player.onGround() && exactRandom.nextInt(3) == 0 ? "j" : "");
                        actions.add((keys.isEmpty() ? "x" : keys) + yaw);
                        world.step(player, yaw, keys);
                    }
                    exactTicks += compareExact(binary, file, world, goal, String.join(",", actions), false);
                }

                int shortest = Integer.MAX_VALUE;
                for (String line : output(binary, file.toString(), "--mouse", "0.5", "--max-dx", "1200")) {
                    if (!line.startsWith("route ")) continue;
                    String[] fields = line.split(" ");
                    if (!line.contains(" --mouse 0.5 --yaw 0 --max-dx 1200 --replay ")) throw new AssertionError(line);
                    int length = compareMouse(binary, file, world, goal, 0.5, 0, 1200, fields[11], true);
                    if (length != Integer.parseInt(fields[1]) || length >= shortest) throw new AssertionError(line);
                    shortest = length;
                    mouseTicks += length;
                    mouseRoutes++;
                }
                if (shortest == Integer.MAX_VALUE) throw new AssertionError("No mouse route for " + file);

                for (double sensitivity : new double[] {0.0, 0.25, 0.5, 0.73, 1.0}) {
                    float yaw = mouseRandom.nextFloat() * 360 - 180;
                    var run = world.new MouseRun(sensitivity, yaw);
                    var actions = new ArrayList<String>();
                    for (int t = 0; t < 48; ++t) {
                        int dx = t < 5 ? 1200 : mouseRandom.nextInt(-1200, 1201);
                        boolean jump = run.player.onGround() && mouseRandom.nextBoolean();
                        String keys = (mouseRandom.nextBoolean() ? "war" : "wr") + (jump ? "j" : "");
                        actions.add(keys + dx);
                        run.step(dx, keys);
                    }
                    mouseTicks += compareMouse(binary, file, world, goal, sensitivity, yaw, 1200,
                            String.join(",", actions), false);
                }
                if (file.getFileName().toString().equals("oblique.course")) {
                    String word = "wrj-191" + ",wr".repeat(11);
                    mouseTicks += compareMouse(binary, file, world, goal, 0.5, 0, 200, word, true);
                    var evidence = output(binary, file.toString(), "--mouse", "0.5", "--max-dx", "200", "--verify", word);
                    if (!evidence.equals(List.of("conditional flat lower 12 replayed upper 12 gap 0"))) {
                        throw new AssertionError(evidence);
                    }
                }
                boolean bridge = file.getFileName().toString().equals("bridge.course");
                if (bridge || file.getFileName().toString().equals("oblique.course")) {
                    mouseTicks += compareMouse(binary, file, world, goal, 0.5, 0, 213,
                            "wrj-213" + ",wr".repeat(11), true);
                    mouseTicks += compareMouse(binary, file, world, goal, 0.5, 0, 213,
                            "wr-213" + ",wr".repeat(10), bridge);
                }
                if (file.getFileName().toString().equals("step.course")) {
                    mouseTicks += compareMouse(binary, file, world, goal, 0.5, 0, 300, "war300,war,war,war,war,war", true);
                }

                // Deliberate misses exercise collisions a planner tries to avoid.
                for (int trial = 0; trial < 12; trial++) {
                    var player = world.spawn();
                    var word = new StringBuilder();
                    for (int t = 0; t < 40; t++) {
                        int code = trial == 0 ? 0 : random.nextInt(player.onGround() ? 32 : 16);
                        move(world, player, code);
                        word.append(Character.forDigit(code, 32));
                    }
                    compare(binary, file, world, goal, word.toString(), false);
                    ticks += word.length();
                }
            }
        }
        System.err.printf("Minecraft matched %d exact-angle routes and additional key traces (%d ticks)%n",
                exactRoutes, exactTicks);
        System.err.printf("Minecraft matched %d mouse routes and additional camera traces (%d ticks)%n",
                mouseRoutes, mouseTicks);
        if (routes == 0) throw new AssertionError("Missing course fixtures");
        System.err.printf("Minecraft matched %d course routes and additional input traces (%d ticks)%n", routes, ticks);
    }

    record Layout(List<Stone> stones, Stone goal, String route) {
        static Layout read(Path file) throws Exception {
            var stones = new ArrayList<Stone>();
            Stone goal = null;
            String route = null;
            for (String line : Files.readAllLines(file)) {
                if (line.startsWith("# best ") && !line.equals("# best unknown")) route = line.split(" ")[3];
                String text = line.split("#", 2)[0].trim();
                if (text.isEmpty()) continue;
                String[] parts = text.split("\\s+");
                int[] v = new int[parts.length - 1];
                for (int i = 0; i < v.length; i++) v[i] = Integer.parseInt(parts[i + 1]);
                int far = parts[0].equals("fill") ? 3 : 0;
                for (int x = Math.min(v[0], v[far]); x <= Math.max(v[0], v[far]); x++) {
                    for (int y = Math.min(v[1], v[far + 1]); y <= Math.max(v[1], v[far + 1]); y++) {
                        for (int z = Math.min(v[2], v[far + 2]); z <= Math.max(v[2], v[far + 2]); z++) {
                            stones.add(new Stone(x, y, z));
                        }
                    }
                }
                if (parts[0].equals("goal")) goal = stones.getLast();
            }
            if (goal == null) throw new AssertionError(file);
            return new Layout(stones, goal, route);
        }
    }

    // Replay every recorded challenge route, including full map sections.
    static void runChallenges(String binary, Path directory) throws Exception {
        int routes = 0, ticks = 0;
        try (var files = Files.walk(directory)) {
            for (var file : files.filter(p -> p.toString().endsWith(".course")).sorted().toList()) {
                var layout = Layout.read(file);
                if (layout.route() == null) continue;
                ticks += compareExact(binary, file, JumpWorld.create(layout.stones()), layout.goal(), layout.route(), true);
                routes++;
            }
        }
        if (routes == 0) throw new AssertionError("Missing challenges");
        System.err.printf("Minecraft matched %d recorded challenge routes (%d ticks)%n", routes, ticks);
    }

    private static void move(JumpWorld world, LocalPlayer player, int code) {
        if (code < 0 || code > 31 || (code >= 16 && !player.onGround())) throw new AssertionError(code);
        int yaw = (code % 8) * 45;
        world.step(player, yaw > 180 ? yaw - 360 : yaw, code >= 16, (code & 8) != 0);
    }

    private static boolean reached(LocalPlayer player, Stone goal) {
        var box = player.getBoundingBox();
        return player.onGround() && player.getY() == goal.y() + 1
                && box.minX + 1e-7 < goal.x() + 1 && box.maxX - 1e-7 >= goal.x()
                && box.minZ + 1e-7 < goal.z() + 1 && box.maxZ - 1e-7 >= goal.z();
    }

    // Derive legal controls from the client's ground flag. Replay each
    // prefix from spawn so no private player state has to be reconstructed.
    private static void checkCorner(String binary, Path file, JumpWorld world, Stone goal) throws Exception {
        int legal = 0, winners = 0;
        for (int a = 0; a < 32; a++) {
            var first = world.spawn();
            move(world, first, a);
            if (reached(first, goal)) throw new AssertionError("One-tick route");
            for (int b = 0; b < (first.onGround() ? 32 : 16); b++) {
                var second = world.spawn();
                move(world, second, a);
                move(world, second, b);
                if (reached(second, goal)) throw new AssertionError("Two-tick route");
                for (int c = 0; c < (second.onGround() ? 32 : 16); c++) {
                    var player = world.spawn();
                    move(world, player, a);
                    move(world, player, b);
                    move(world, player, c);
                    legal++;
                    if (!reached(player, goal)) continue;
                    String word = "" + Character.forDigit(a, 32) + Character.forDigit(b, 32) + Character.forDigit(c, 32);
                    var evidence = output(binary, file.toString(), "--grid", "--verify", word);
                    if (!evidence.equals(List.of("certified corner lower 3 upper 3 gap 0"))) throw new AssertionError(word);
                    compare(binary, file, world, goal, word, true);
                    winners++;
                }
            }
        }
        if (legal != 12288 || winners != 112) throw new AssertionError(legal + " routes, " + winners + " winners");
        System.err.printf("Minecraft checked %d legal three-tick corner routes, %d certified winners%n", legal, winners);
    }

    private static void compare(String binary, Path file, JumpWorld world, Stone goal, String word, boolean winner)
            throws Exception {
        var lines = output(binary, file.toString(), "--grid", "--replay", word);
        if (lines.size() != word.length()) throw new AssertionError(lines);
        var p = world.spawn();
        for (int i = 0; i < word.length(); i++) {
            move(world, p, Character.digit(word.charAt(i), 32));
            checkTick(file, goal, word, winner, lines, i, p, false);
        }
    }

    private static int compareMouse(String binary, Path file, JumpWorld world, Stone goal,
            double sensitivity, float yaw, int cap, String word, boolean winner) throws Exception {
        var lines = output(binary, file.toString(), "--mouse", Double.toString(sensitivity),
                "--yaw", Float.toString(yaw), "--max-dx", Integer.toString(cap), "--replay", word);
        var actions = word.split(",");
        if (lines.size() != actions.length) throw new AssertionError(lines);
        var run = world.new MouseRun(sensitivity, yaw);
        for (int i = 0; i < actions.length; ++i) {
            String keys = keys(actions[i]), count = actions[i].substring(keys.length());
            int dx = count.isEmpty() ? 0 : Integer.parseInt(count);
            if (dx < -cap || dx > cap) throw new AssertionError(actions[i]);
            run.step(dx, keys);
            checkTick(file, goal, word, winner, lines, i, run.player, true);
        }
        return actions.length;
    }

    private static String keys(String token) {
        int end = 0;
        while (end < token.length() && "wasdrjx".indexOf(token.charAt(end)) >= 0) end++;
        if (end == 0) throw new AssertionError(token);
        return token.substring(0, end);
    }

    // A tick without a number keeps the last view angle, initially zero.
    private static int compareExact(String binary, Path file, JumpWorld world, Stone goal,
            String word, boolean winner) throws Exception {
        var lines = output(binary, file.toString(), "--replay", word);
        var actions = word.split(",");
        if (lines.size() != actions.length) throw new AssertionError(lines);
        var player = world.spawn();
        float yaw = 0;
        for (int i = 0; i < actions.length; ++i) {
            String keys = keys(actions[i]), angle = actions[i].substring(keys.length());
            if (!angle.isEmpty()) yaw = Float.parseFloat(angle);
            world.step(player, yaw, keys);
            checkTick(file, goal, word, winner, lines, i, player, true);
        }
        return actions.length;
    }

    private static void checkTick(Path file, Stone goal, String word, boolean winner, List<String> lines,
            int i, LocalPlayer p, boolean mouse) {
        boolean reached = reached(p, goal);
        if (winner && reached != (i + 1 == lines.size())) throw new AssertionError(file + " " + word);
        var v = p.getDeltaMovement();
        String expected = (i + 1) + " " + doubleToRawLongBits(p.getX()) + " " + doubleToRawLongBits(p.getY())
                + " " + doubleToRawLongBits(p.getZ()) + " " + doubleToRawLongBits(v.x)
                + " " + doubleToRawLongBits(v.y) + " " + doubleToRawLongBits(v.z)
                + " " + (p.onGround() ? 1 : 0) + " " + (p.isSprinting() ? 1 : 0)
                + " " + (p.horizontalCollision && !p.minorHorizontalCollision ? 1 : 0) + " " + (reached ? 1 : 0);
        if (mouse) expected += " " + Float.floatToRawIntBits(p.getYRot());
        if (!expected.equals(lines.get(i))) {
            throw new AssertionError(file + " " + word + "\nvanilla " + expected + "\n stride " + lines.get(i));
        }
    }

    private static List<String> output(String... command) throws Exception {
        var child = new ProcessBuilder(command).redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try (var reader = child.inputReader()) {
            var lines = reader.lines().toList();
            if (child.waitFor() != 0) throw new AssertionError(List.of(command));
            return lines;
        } finally {
            child.destroy();
        }
    }
}
