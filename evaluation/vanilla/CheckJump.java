package com.nettarion.stride.oracle;

import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.stream.Collectors;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;

import static java.lang.Double.doubleToRawLongBits;

public final class CheckJump {
    record Stone(int x, int y, int z) {
        Stone(int x, int z) { this(x, 0, z); }
    }

    public static void main(String[] args) throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        String version = SharedConstants.getCurrentVersion().name();
        if (!version.equals(args[2])) throw new AssertionError("Unexpected Minecraft " + version);
        CheckCourse.run(args[3], java.nio.file.Path.of(args[4]));
        CheckCourse.runChallenges(args[3], java.nio.file.Path.of(args[5]));

        // Grazing a face on tick 12 can change the displacement by less than 1e-7.
        var a = new Stone(1, 2);
        var b = new Stone(2, 2);
        int[] graze = {-45, -90, -90, -45, 0, 180, 0, 90, 135, 180, 135, 0};
        int cases = compareWorld(args[0], List.of(a), List.of(graze));
        cases += compareWorld(args[0], List.of(a, a), List.of(graze));
        cases += compareWorld(args[0], List.of(a, b), List.of(graze));
        cases += compareWorld(args[0], List.of(b, a), List.of(graze));
        cases += compareWorld(args[0], List.of(b), List.of(
                new int[]{-45, 0, 180, -135, -135, 0, 0, 0, -135, -45, 90, 0}));
        cases += compareWorld(args[0], List.of(new Stone(1, -2)), List.of(
                new int[]{-135, 180, 0, -45, -45, 180, 180, 180, -45, -135, 90, 180}));

        // Only the lower-X block intersects the player before the X move.
        int[] corner = {-45, -90, -90, 90, -135, 45, 90, -45, 45, 45, 180, -90};
        cases += compareWorld(args[0], List.of(a), List.of(corner));
        cases += compareWorld(args[0], List.of(a, b), List.of(corner));
        cases += compareWorld(args[0], List.of(b, a), List.of(corner));

        int[] tiny = {0, 0, 0, -45, -45, 135, 0, 135, 90, -45, 135, -90};
        cases += compareWorld(args[0], List.of(), List.of(tiny));
        cases += compareWorld(args[0], List.of(new Stone(0, 2)), List.of(tiny));

        // Straddle the horizontal velocity cutoff.
        cases += compareWorld(args[0], List.of(), List.of(
                new int[]{0, 180, 180, 0, 180, 0, 180, 0, 180, 180, 180, 180},
                new int[]{0, 180, 180, 0, 180, 180, 0, 0, 180, 180, 180, 180}));

        int pairs = checkPairs(args[0], args[1]);
        var reverse = List.of(new Stone(0, 3), new Stone(0, 1));
        pairs += compareWorld(args[0], reverse, List.of(
                landing(args[1], reverse, 180, "--dual"), landing(args[1], reverse, 180, "--guided")), reverse);
        int triples = 0;
        for (var course : List.of(
                List.of(new Stone(0, 3), new Stone(3, 4), new Stone(4, 7)),
                List.of(new Stone(0, 3), new Stone(0, 1), new Stone(0, 3)))) {
            triples += compareWorld(args[0], course, List.of(landing(args[1], course, 0, "--dual")), course);
        }
        var runway = List.of(3, 7, 11, 15, 19, 24, 28, 32, 37, 41).stream()
                .map(z -> new Stone(0, z)).toList();
        int longRoutes = compareWorld(args[0], runway, List.of(landing(args[1], runway, 0, "--support")), runway);
        var slalom = List.of(new Stone(0, 3), new Stone(3, 4), new Stone(4, 7), new Stone(7, 8),
                new Stone(8, 11), new Stone(11, 13), new Stone(13, 16), new Stone(16, 17),
                new Stone(17, 20), new Stone(20, 21));
        longRoutes += compareWorld(args[0], slalom, List.of(
                plan(args[1], slalom, -90, "best so far", "--guided", "--limit", "120"),
                plan(args[1], slalom, -90, "best so far", "--guided", "--limit", "100000")), slalom);
        var turns = new ArrayList<int[]>();
        for (int launch = -135; launch <= 180; launch += 45) {
            for (int steer = -135; steer <= 180; steer += 45) {
                turns.add(new int[]{launch, steer});
            }
        }
        int arrivals = 0;
        List<Stone> floor = new ArrayList<>();
        for (int x = -3; x <= 3; x++) {
            for (int z = -3; z <= 3; z++) {
                var target = new Stone(x, z);
                floor.add(target);
                cases += compareWorld(args[0], List.of(target), turns);
                var winners = new ArrayList<int[]>();
                for (int exit = -135; exit <= 180; exit += 45) {
                    var inputs = landing(args[1], List.of(target), exit);
                    if (inputs != null) winners.add(inputs);
                }
                arrivals += compareWorld(args[0], List.of(target), winners, List.of(target));
            }
        }
        cases += compareWorld(args[0], floor, turns);
        if (arrivals == 0) throw new AssertionError("No optimized landings to check");
        cases += arrivals;
        System.err.printf("Minecraft %s matched %d single jumps (%d optimized), %d pairs, %d triples and %d ten-jump routes (%d total ticks)%n",
                version, cases, arrivals, pairs, triples, longRoutes, 12 * cases + 24 * pairs + 36 * triples + 120 * longRoutes);
    }

    static int checkPairs(String jump, String land) throws Exception {
        var gap = List.of(new Stone(0, 2), new Stone(0, 7));
        var straight = List.of(new Stone(0, 3), new Stone(0, 6));
        var turn = List.of(new Stone(0, 3), new Stone(4, 3));
        int[] greedy = new int[24];
        greedy[1] = 180; // Fast first arrival, then a side impact on tick 24.
        int cases = compareWorld(jump, gap, List.of(greedy));
        cases += compareWorld(jump, gap, List.of(
                landing(land, gap, 0, "--yaws", "0,180"), landing(land, gap, 0)), gap);
        cases += compareWorld(jump, straight, List.of(landing(land, straight, 0),
                landing(land, straight, 0, "--prefix", "0,0,0,0,0,0,0,0,0,0,0,0")), straight);
        cases += compareWorld(jump, turn, List.of(landing(land, turn, -90)), turn);
        var stretch = List.of(new Stone(0, 1), new Stone(0, 6));
        cases += compareWorld(jump, stretch, List.of(landing(land, stretch, 0, "--support")), stretch);
        return cases;
    }

    // Replay the planner's inputs without passing its predicted states to Minecraft.
    static int[] landing(String binary, List<Stone> goals, int exit, String... options) throws Exception {
        return plan(binary, goals, exit, "optimal", options);
    }

    static int[] plan(String binary, List<Stone> goals, int exit, String status, String... options) throws Exception {
        var target = goals.getLast();
        var command = new ArrayList<>(List.of(binary, "" + target.x, "" + target.z, "" + exit));
        for (var stone : goals.subList(0, goals.size() - 1)) {
            command.addAll(List.of("--via", "" + stone.x, "" + stone.z));
        }
        command.addAll(List.of(options));
        var child = new ProcessBuilder(command).redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try (var output = child.inputReader()) {
            var lines = output.lines().toList();
            if (child.waitFor() != 0 || lines.isEmpty()) throw new AssertionError(lines);
            String last = lines.getLast();
            if (last.equals("unreachable with these inputs")) return null;
            String stones = goals.stream().map(b -> b.x + " " + b.z).collect(Collectors.joining(" "));
            if (!last.startsWith("./stride jump ") || !last.endsWith(" " + stones)
                    || lines.stream().noneMatch(line -> line.startsWith(status + " "))) throw new AssertionError(lines);
            int[] yaws = Arrays.stream(last.split(" ")[2].split(",")).mapToInt(Integer::parseInt).toArray();
            if (yaws.length != 12 * goals.size()) throw new AssertionError(lines);
            return yaws;
        } finally {
            child.destroy();
        }
    }

    static int compareWorld(String binary, List<Stone> stones, List<int[]> schedules) throws Exception {
        return compareWorld(binary, stones, schedules, List.of());
    }

    static int compareWorld(String binary, List<Stone> stones, List<int[]> schedules, List<Stone> goals) throws Exception {
        for (var yaws : schedules) {
            String input = Arrays.stream(yaws).mapToObj(Integer::toString).collect(Collectors.joining(","));
            var command = new ArrayList<>(List.of(binary, input));
            for (var b : stones) {
                command.add("" + b.x);
                command.add("" + b.z);
            }
            var world = JumpWorld.create(stones);
            var p = world.spawn();
            Process child = new ProcessBuilder(command).redirectError(ProcessBuilder.Redirect.INHERIT).start();
            try (var output = child.inputReader()) {
                for (int tick = 1; tick <= Math.max(12, yaws.length); tick++) {
                    int phase = (tick - 1) % 12 + 1;
                    world.step(p, yaws[Math.min(tick - 1, yaws.length - 1)], phase == 1);
                    if (!goals.isEmpty() && phase >= 11) {
                        var goal = goals.get((tick - 1) / 12);
                        var box = p.getBoundingBox();
                        if (box.maxX - 1e-7 < goal.x || box.minX + 1e-7 >= goal.x + 1
                                || box.maxZ - 1e-7 < goal.z || box.minZ + 1e-7 >= goal.z + 1
                                || (phase == 12 && !p.onGround())) throw new AssertionError(command);
                    }
                    var v = p.getDeltaMovement();
                    String expected = tick + " " + doubleToRawLongBits(p.getX()) + " " + doubleToRawLongBits(p.getY())
                            + " " + doubleToRawLongBits(p.getZ()) + " " + doubleToRawLongBits(v.x)
                            + " " + doubleToRawLongBits(v.y) + " " + doubleToRawLongBits(v.z) + " " + (p.onGround() ? 1 : 0);
                    String actual = output.readLine();
                    if (!expected.equals(actual)) throw new AssertionError(command + "\nvanilla " + expected + "\n stride " + actual);
                }
                if (output.readLine() != null || child.waitFor() != 0) throw new AssertionError(command);
            } finally {
                child.destroy();
            }
        }
        return schedules.size();
    }
}
