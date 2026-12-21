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
        try (var files = Files.list(directory)) {
            for (var file : files.filter(p -> p.toString().endsWith(".course")).sorted().toList()) {
                var stones = new ArrayList<Stone>();
                Stone goal = null;
                for (String line : Files.readAllLines(file)) {
                    String text = line.split("#", 2)[0].trim();
                    if (text.isEmpty()) continue;
                    String[] parts = text.split("\\s+");
                    var b = new Stone(Integer.parseInt(parts[1]), Integer.parseInt(parts[2]), Integer.parseInt(parts[3]));
                    stones.add(b);
                    if (parts[0].equals("goal")) goal = b;
                }
                if (goal == null) throw new AssertionError(file);
                var world = JumpWorld.create(stones);
                if (file.getFileName().toString().equals("corner.course")) {
                    checkCorner(binary, file, world, goal);
                }
                int best = Integer.MAX_VALUE;
                for (String line : output(binary, file.toString(), "--limit", "100000")) {
                    if (!line.startsWith("route ")) continue;
                    String[] fields = line.split(" ", -1);
                    String word = fields[5];
                    if (word.length() != Integer.parseInt(fields[1]) || word.length() >= best) throw new AssertionError(line);
                    best = word.length();
                    compare(binary, file, world, goal, word, true);
                    ticks += best;
                    routes++;
                }
                if (best == Integer.MAX_VALUE) throw new AssertionError("No route for " + file);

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
                        boolean left = mouseRandom.nextBoolean();
                        actions.add((jump ? (left ? "b" : "j") : (left ? "l" : "f")) + dx);
                        run.step(dx, jump, left);
                    }
                    mouseTicks += compareMouse(binary, file, world, goal, sensitivity, yaw, 1200,
                            String.join(",", actions), false);
                }
                if (file.getFileName().toString().equals("oblique.course")) {
                    String word = "j-191" + ",f0".repeat(11);
                    mouseTicks += compareMouse(binary, file, world, goal, 0.5, 0, 200, word, true);
                    var evidence = output(binary, file.toString(), "--mouse", "0.5", "--max-dx", "200", "--verify", word);
                    if (!evidence.equals(List.of("conditional flat lower 12 replayed upper 12 gap 0"))) {
                        throw new AssertionError(evidence);
                    }
                }
                boolean bridge = file.getFileName().toString().equals("bridge.course");
                if (bridge || file.getFileName().toString().equals("oblique.course")) {
                    mouseTicks += compareMouse(binary, file, world, goal, 0.5, 0, 213,
                            "j-213" + ",f0".repeat(11), true);
                    mouseTicks += compareMouse(binary, file, world, goal, 0.5, 0, 213,
                            "f-213" + ",f0".repeat(10), bridge);
                }
                if (file.getFileName().toString().equals("step.course")) {
                    mouseTicks += compareMouse(binary, file, world, goal, 0.5, 0, 300, "l300,l0,l0,l0,l0,l0", true);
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
        System.err.printf("Minecraft matched %d mouse routes and additional camera traces (%d ticks)%n",
                mouseRoutes, mouseTicks);
        if (routes == 0) throw new AssertionError("Missing course fixtures");
        System.err.printf("Minecraft matched %d course routes and additional input traces (%d ticks)%n", routes, ticks);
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
                    var evidence = output(binary, file.toString(), "--verify", word);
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
        var lines = output(binary, file.toString(), "--replay", word);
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
            int mode = "fljb".indexOf(actions[i].charAt(0));
            int dx = Integer.parseInt(actions[i].substring(1));
            if (mode < 0 || dx < -cap || dx > cap) throw new AssertionError(actions[i]);
            run.step(dx, mode >= 2, (mode & 1) != 0);
            checkTick(file, goal, word, winner, lines, i, run.player, true);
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
