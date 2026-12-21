package com.nettarion.stride.oracle;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.Random;
import net.minecraft.client.player.LocalPlayer;

import static com.nettarion.stride.oracle.Check.Stone;
import static java.lang.Double.doubleToRawLongBits;

// Replay routes in Minecraft and compare every tick's bits with Stride's.
final class CheckRoutes {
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

    static void run(String binary, Path directory) throws Exception {
        int routes = 0, ticks = 0, traces = 0;
        var random = new Random(5113);
        try (var files = Files.walk(directory)) {
            for (var file : files.filter(p -> p.toString().endsWith(".course")).sorted().toList()) {
                var layout = Layout.read(file);
                var world = JumpWorld.create(layout.stones());
                if (layout.route() != null) {
                    ticks += compare(binary, file, world, layout.goal(), layout.route(), true);
                    routes++;
                }
                // Planned routes avoid most trouble. Random keys do not.
                if (!file.toString().contains("/jumps/")) continue;
                for (int trial = 0; trial < 6; trial++, traces++) {
                    ticks += compare(binary, file, world, layout.goal(), wander(world, random), false);
                }
            }
        }
        if (routes == 0) throw new AssertionError("Missing challenges");
        System.err.printf("Minecraft matched %d recorded routes and %d random traces (%d ticks)%n", routes, traces, ticks);
    }

    // Every legal key set, mostly in motion and often into walls. Hold some
    // choices so sprint, walking and coasting all build up.
    private static String wander(JumpWorld world, Random random) {
        var player = world.spawn();
        var actions = new ArrayList<String>();
        String held = "";
        float yaw = 0;
        for (int t = 0; t < 60; t++) {
            if (t == 0 || random.nextInt(3) == 0) {
                held = List.of("", "w", "s").get(random.nextInt(3)) + List.of("", "a", "d").get(random.nextInt(3))
                        + (random.nextBoolean() ? "r" : "");
            }
            if (random.nextInt(4) == 0) {
                yaw = random.nextInt(4) == 0 ? 90 * random.nextInt(-4, 5) : random.nextFloat() * 720 - 360;
            }
            String keys = held + (player.onGround() && random.nextInt(3) == 0 ? "j" : "");
            actions.add((keys.isEmpty() ? "x" : keys) + yaw);
            world.step(player, yaw, keys);
        }
        return String.join(",", actions);
    }

    private static boolean reached(LocalPlayer player, Stone goal) {
        var box = player.getBoundingBox();
        return player.onGround() && player.getY() == goal.y() + 1
                && box.minX + 1e-7 < goal.x() + 1 && box.maxX - 1e-7 >= goal.x()
                && box.minZ + 1e-7 < goal.z() + 1 && box.maxZ - 1e-7 >= goal.z();
    }

    // A tick without a number keeps the last view angle, initially zero.
    static int compare(String binary, Path file, JumpWorld world, Stone goal, String route, boolean winner)
            throws Exception {
        var child = new ProcessBuilder(binary, file.toString(), "--replay", route)
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        List<String> lines;
        try (var reader = child.inputReader()) {
            lines = reader.lines().toList();
            if (child.waitFor() != 0) throw new AssertionError(file + " " + route);
        } finally {
            child.destroy();
        }
        var actions = route.split(",");
        if (lines.size() != actions.length) throw new AssertionError(lines);
        var p = world.spawn();
        float yaw = 0;
        for (int i = 0; i < actions.length; ++i) {
            int end = 0;
            while (end < actions[i].length() && "wasdrjx".indexOf(actions[i].charAt(end)) >= 0) end++;
            if (end < actions[i].length()) yaw = Float.parseFloat(actions[i].substring(end));
            world.step(p, yaw, actions[i].substring(0, end));
            boolean reached = reached(p, goal);
            if (winner && reached != (i + 1 == lines.size())) throw new AssertionError(file + " " + route);
            var v = p.getDeltaMovement();
            String expected = (i + 1) + " " + doubleToRawLongBits(p.getX()) + " " + doubleToRawLongBits(p.getY())
                    + " " + doubleToRawLongBits(p.getZ()) + " " + doubleToRawLongBits(v.x)
                    + " " + doubleToRawLongBits(v.y) + " " + doubleToRawLongBits(v.z)
                    + " " + (p.onGround() ? 1 : 0) + " " + (p.isSprinting() ? 1 : 0)
                    + " " + (p.horizontalCollision && !p.minorHorizontalCollision ? 1 : 0) + " " + (reached ? 1 : 0);
            if (!expected.equals(lines.get(i))) {
                throw new AssertionError(file + " " + route + "\nvanilla " + expected + "\n stride " + lines.get(i));
            }
        }
        return actions.length;
    }
}
