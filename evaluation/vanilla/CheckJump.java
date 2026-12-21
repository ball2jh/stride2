package com.nettarion.stride.oracle;

import com.nettarion.stride.simulator.PlayerInput;
import com.nettarion.stride.simulator.world.WorldSnapshot;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import java.util.stream.Collectors;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;

import static java.lang.Double.doubleToRawLongBits;

public final class CheckJump {
    record Stone(int x, int z) {}

    public static void main(String[] args) throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        String version = SharedConstants.getCurrentVersion().name();
        if (!version.equals("26.2")) throw new AssertionError("Unexpected Minecraft " + version);

        // Grazing a face on tick 12 can change the displacement by less than 1e-7.
        var a = new Stone(-1, 3);
        var b = new Stone(0, 3);
        int[] graze = {0, 45, 45, 45, 45, 45, 45, -45, 0, 180, 180, 0};
        int cases = compareWorld(args[0], List.of(a), List.of(graze));
        cases += compareWorld(args[0], List.of(a, a), List.of(graze));
        cases += compareWorld(args[0], List.of(a, b), List.of(graze));
        cases += compareWorld(args[0], List.of(b, a), List.of(graze));
        cases += compareWorld(args[0], List.of(b), List.of(
                new int[]{0, 45, -90, 0, 0, 45, -45, 45, 45, 180, 0, 0}));
        cases += compareWorld(args[0], List.of(new Stone(1, 1)), List.of(
                new int[]{0, -45, -90, -45, -90, 180, 0, 180, 0, 0, -45, 0}));

        // Only the lower-X block intersects the player before the X move.
        int[] corner = {-45, 0, -45, -45, 180, 90, 135, 180, -45, 180, -45, 45};
        var left = new Stone(1, 2);
        var right = new Stone(2, 2);
        cases += compareWorld(args[0], List.of(left), List.of(corner));
        cases += compareWorld(args[0], List.of(left, right), List.of(corner));
        cases += compareWorld(args[0], List.of(right, left), List.of(corner));

        // Straddle the horizontal velocity cutoff.
        cases += compareWorld(args[0], List.of(), List.of(
                new int[]{0, 180, 180, 0, 180, 0, 180, 0, 180, 180, 180, 180},
                new int[]{0, 180, 180, 0, 180, 180, 0, 0, 180, 180, 180, 180}));

        int pairs = checkPairs(args[0], args[1]);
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
        System.err.printf("Minecraft %s matched %d single jumps (%d optimized) and %d pairs (%d total ticks)%n",
                version, cases, arrivals, pairs, 12 * cases + 24 * pairs);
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
        return cases;
    }

    // Replay the planner's inputs without passing its predicted states to Minecraft.
    static int[] landing(String binary, List<Stone> goals, int exit, String... options) throws Exception {
        var target = goals.getLast();
        var command = new ArrayList<>(List.of(binary, "" + target.x, "" + target.z, "" + exit));
        if (goals.size() == 2) command.addAll(List.of("--via", "" + goals.getFirst().x, "" + goals.getFirst().z));
        command.addAll(List.of(options));
        var child = new ProcessBuilder(command).redirectError(ProcessBuilder.Redirect.INHERIT).start();
        try (var output = child.inputReader()) {
            var lines = output.lines().toList();
            if (child.waitFor() != 0 || lines.isEmpty()) throw new AssertionError(lines);
            String last = lines.getLast();
            if (last.equals("unreachable with these inputs")) return null;
            String stones = goals.stream().map(b -> b.x + " " + b.z).collect(Collectors.joining(" "));
            if (!last.startsWith("./stride jump ") || !last.endsWith(" " + stones)
                    || lines.stream().noneMatch(line -> line.startsWith("optimal "))) throw new AssertionError(lines);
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
        var grid = WorldSnapshot.builder(WorldSnapshot.OutsideRegion.ROLLOUT_TERMINATING,
                -16, -8, -16, 32, 24, 32).palette(
                WorldSnapshot.BlockEntry.builder(Block.getId(Blocks.AIR.defaultBlockState()), "minecraft:air").build(),
                WorldSnapshot.BlockEntry.builder(Block.getId(Blocks.STONE.defaultBlockState()), "minecraft:stone").fullCube().build());
        grid.set(0, 0, 0, 1);
        for (var b : stones) grid.set(b.x, 0, b.z, 1);
        var world = grid.build();
        for (var yaws : schedules) {
            String input = Arrays.stream(yaws).mapToObj(Integer::toString).collect(Collectors.joining(","));
            var command = new ArrayList<>(List.of(binary, input));
            for (var b : stones) {
                command.add("" + b.x);
                command.add("" + b.z);
            }
            var h = HeadlessPlayer.create(HeadlessLevel.create(world));
            var p = h.player();
            p.setPos(0.5, 1.0, 0.5);
            p.setOnGround(true);
            Process child = new ProcessBuilder(command).redirectError(ProcessBuilder.Redirect.INHERIT).start();
            try (var output = child.inputReader()) {
                for (int tick = 1; tick <= Math.max(12, yaws.length); tick++) {
                    int phase = (tick - 1) % 12 + 1;
                    h.apply(new PlayerInput(true, false, false, false, phase == 1, false, true,
                            yaws[Math.min(tick - 1, yaws.length - 1)], 0f));
                    h.tick();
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
