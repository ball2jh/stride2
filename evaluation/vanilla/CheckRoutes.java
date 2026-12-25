package com.nettarion.stride.oracle;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.List;
import java.util.Random;
import java.util.concurrent.Callable;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.core.BlockPos;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.entity.LivingEntity;
import net.minecraft.world.entity.Pose;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.AABB;

import static com.nettarion.stride.oracle.Check.Stone;
import static java.lang.Double.doubleToRawLongBits;

// Replay routes in Minecraft and compare every tick's bits with Stride's.
final class CheckRoutes {
    // A leg of a whole map, from one checkpoint to another.
    record Leg(BlockPos from, BlockPos to, String route) {}

    record Layout(List<Geometry.Block> blocks, List<AABB> goal, String route, List<Leg> legs) {
        static Layout read(Path file) throws Exception {
            var blocks = new ArrayList<Geometry.Block>();
            var shapes = new HashMap<String, BlockState>();
            List<AABB> goal = null;
            String route = null;
            var checkpoints = new HashMap<String, BlockPos>();
            var legs = new ArrayList<Leg>();
            for (String line : Files.readAllLines(file)) {
                if (line.startsWith("# best ") && !line.equals("# best unknown")) route = line.split(" ")[3];
                String[] note = line.split(" ");
                if (line.startsWith("# checkpoint ")) {
                    checkpoints.put(note[2], new BlockPos(Integer.parseInt(note[3]), Integer.parseInt(note[4]), Integer.parseInt(note[5])));
                } else if (line.startsWith("# leg ")) {
                    legs.add(new Leg(checkpoints.get(note[2]), checkpoints.get(note[3]), note[5]));
                }
                String text = line.split("#", 2)[0].trim();
                // Blocks that change later have no recorded route to replay.
                if (text.isEmpty() || text.startsWith("later ") || text.startsWith("sight ")) continue;
                String[] parts = text.split("\\s+");
                if (parts[0].equals("shape")) {
                    var state = Geometry.parse(parts[1]);
                    if (!text.equals("shape " + parts[1] + " " + Geometry.describe(state))) throw new AssertionError(line);
                    shapes.put(parts[1], state);
                    continue;
                }
                boolean goes = parts[0].equals("goal");
                // The goal may have a shape of its own.
                if (goes && shapes.containsKey(parts[1])) parts = Arrays.copyOfRange(parts, 1, parts.length);
                int[] v = new int[parts.length - 1];
                for (int i = 0; i < v.length; i++) v[i] = Integer.parseInt(parts[i + 1]);
                int far = v.length - 3;
                var state = shapes.getOrDefault(parts[0], Blocks.STONE.defaultBlockState());
                for (int x = Math.min(v[0], v[far]); x <= Math.max(v[0], v[far]); x++) {
                    for (int y = Math.min(v[1], v[far + 1]); y <= Math.max(v[1], v[far + 1]); y++) {
                        for (int z = Math.min(v[2], v[far + 2]); z <= Math.max(v[2], v[far + 2]); z++) {
                            blocks.add(new Geometry.Block(x, y, z, state));
                        }
                    }
                }
                if (goes) goal = tops(state, v[0], v[1], v[2]);
            }
            if (goal == null) throw new AssertionError(file);
            return new Layout(blocks, goal, route, legs);
        }
    }

    static void run(String binary, Path directory) throws Exception {
        int routes = 0, ticks = 0, traces = 0;
        var random = new Random(5113);
        try (var files = Files.walk(directory)) {
            for (var file : files.filter(p -> p.toString().endsWith(".course")).sorted().toList()) {
                var layout = Layout.read(file);
                var world = JumpWorld.of(layout.blocks());
                if (layout.route() != null) {
                    ticks += compare(binary, file, world, layout.goal(), layout.route(), true);
                    routes++;
                }
                for (var leg : layout.legs()) {
                    var state = world.getBlockState(leg.to());
                    var goal = tops(state, leg.to().getX(), leg.to().getY(), leg.to().getZ());
                    ticks += compare(binary, file, world, goal, leg.route(), true, leg);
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

    // Random players in cluttered worlds. Some are full of one kind of block and
    // dotted with others, some mix a few kinds with rules of their own.
    static void shapes(String binary) throws Exception {
        var all = List.copyOf(Geometry.all());
        var special = all.stream().filter(s -> Geometry.describe(s).matches(".* [a-z].*")).toList();
        var worlds = new ArrayList<Callable<Integer>>();
        for (int trial = 0; trial < TRIALS * all.size(); trial++) {
            var random = new Random(26041 + trial);
            var shape = all.get(trial % all.size());
            worlds.add(() -> clutter(binary, random, List.of(shape), all));
        }
        for (int trial = 0; trial < 4 * TRIALS * special.size(); trial++) {
            var random = new Random(-1 - trial);
            var some = List.of(special.get(trial % special.size()), special.get(random.nextInt(special.size())),
                    special.get(random.nextInt(special.size())));
            worlds.add(() -> clutter(binary, random, some, some));
        }
        int ticks = 0, traces = 0;
        for (var world : worlds) {
            int length = world.call();
            ticks += length;
            if (length > 0) traces++;
        }
        System.err.printf("Minecraft matched %d kinds of block in %d random worlds (%d ticks)%n", all.size(), traces, ticks);
    }

    private static final int TRIALS = Integer.getInteger("trials", 1);

    private static int clutter(String binary, Random random, List<BlockState> main, List<BlockState> other)
            throws Exception {
        var cube = Blocks.STONE.defaultBlockState();
        var goal = new Stone(40, 0, 40);
        // From an open floor to a shaft packed with blocks.
        int above = random.nextInt(5) * 14 + 2;
        var blocks = new ArrayList<Geometry.Block>();
        for (int x = -5; x <= 5; x++) {
            for (int z = -5; z <= 5; z++) {
                for (int y = -1; y <= 3; y++) {
                    if (x == 0 && z == 0 && y >= 0) continue;
                    if (random.nextInt(100) >= (y == 0 ? 55 : y == -1 ? 90 : above)) continue;
                    int pick = random.nextInt(10);
                    var state = pick < 5 ? main.get(random.nextInt(main.size()))
                            : pick < 8 ? cube : other.get(random.nextInt(other.size()));
                    blocks.add(new Geometry.Block(x, y, z, state));
                }
            }
        }
        if (random.nextInt(6) == 0) hatches(random, blocks);
        var world = JumpWorld.of(blocks);
        // Some shapes stick out into the start.
        if (!world.noCollision(world.spawn())) return 0;
        var file = Files.createTempFile("stride", ".course");
        Files.writeString(file, Geometry.course(blocks, goal));
        int ticks = compare(binary, file, world, tops(goal), wander(world, random), false);
        Files.delete(file);
        return ticks;
    }

    // Ladders with an open trapdoor on top, which may face the same way.
    private static void hatches(Random random, List<Geometry.Block> blocks) throws Exception {
        for (int i = 0; i < 12; i++) {
            int x = random.nextInt(-2, 3), z = random.nextInt(-2, 3);
            if (x == 0 && z == 0) continue;
            blocks.removeIf(b -> b.x() == x && b.z() == z && b.y() > 0);
            var ways = List.of("north", "east", "south", "west");
            String way = ways.get(random.nextInt(4)), other = random.nextInt(4) == 0 ? ways.get(random.nextInt(4)) : way;
            blocks.add(new Geometry.Block(x, 1, z, Geometry.parse("ladder[facing=" + way + "]")));
            blocks.add(new Geometry.Block(x, 2, z, Geometry.parse("oak_trapdoor[open=true,facing=" + other + "]")));
        }
    }

    // Every legal key set, mostly in motion and often into walls. Hold some
    // choices so sprint, walking and coasting all build up.
    private static String wander(JumpWorld world, Random random) {
        var player = world.spawn();
        var actions = new ArrayList<String>();
        String held = "";
        boolean jump = false;
        float yaw = 0, pitch = 0;
        for (int t = 0; t < 60; t++) {
            if (t == 0 || random.nextInt(3) == 0) {
                held = List.of("", "w", "s").get(random.nextInt(3)) + List.of("", "a", "d").get(random.nextInt(3))
                        + (random.nextBoolean() ? "r" : "") + (random.nextInt(4) == 0 ? "c" : "");
            }
            if (random.nextInt(4) == 0) {
                yaw = random.nextInt(4) == 0 ? 90 * random.nextInt(-4, 5) : random.nextFloat() * 720 - 360;
            }
            if (random.nextInt(8) == 0) pitch = random.nextFloat() * 180 - 90;
            if (random.nextInt(4) == 0) jump = random.nextInt(3) == 0;
            // Hold jump in the air at times, as a swimmer or climber would.
            String keys = held + (jump || player.onGround() && random.nextInt(3) == 0 ? "j" : "");
            actions.add((keys.isEmpty() ? "x" : keys) + yaw + "/" + pitch);
            world.step(player, yaw, pitch, keys);
        }
        return String.join(",", actions);
    }

    // The highest parts of a block, where a player can arrive.
    private static List<AABB> tops(BlockState state, int x, int y, int z) {
        var boxes = state.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO).toAabbs();
        double top = boxes.stream().mapToDouble(b -> b.maxY).max().orElseThrow();
        return boxes.stream().filter(b -> b.maxY == top).map(b -> b.move(x, y, z)).toList();
    }

    static List<AABB> tops(Stone goal) {
        return tops(Blocks.STONE.defaultBlockState(), goal.x(), goal.y(), goal.z());
    }

    private static String bits(double value) {
        return Long.toString(doubleToRawLongBits(value));
    }

    private static boolean reached(LocalPlayer player, List<AABB> goal) {
        var box = player.getBoundingBox();
        return player.onGround() && goal.stream().anyMatch(top -> player.getY() == top.maxY
                && box.minX + 1e-7 < top.maxX && box.maxX - 1e-7 >= top.minX
                && box.minZ + 1e-7 < top.maxZ && box.maxZ - 1e-7 >= top.minZ);
    }

    private static boolean wet(LocalPlayer p) {
        return p.isInLiquid() || p.isEyeInFluid(FluidTags.WATER) || p.isEyeInFluid(FluidTags.LAVA);
    }

    private static int wait(LocalPlayer player) throws ReflectiveOperationException {
        var field = LivingEntity.class.getDeclaredField("noJumpDelay");
        field.setAccessible(true);
        return field.getInt(player);
    }

    // A tick without a number keeps the last view angle, initially zero.
    static int compare(String binary, Path file, JumpWorld world, List<AABB> goal, String route, boolean winner)
            throws Exception {
        return compare(binary, file, world, goal, route, winner, null);
    }

    private static int compare(String binary, Path file, JumpWorld world, List<AABB> goal, String route,
            boolean winner, Leg leg) throws Exception {
        var p = world.spawn();
        var command = new ArrayList<>(List.of(binary, file.toString(), "--replay", route));
        if (leg != null) {
            var at = leg.from();
            var floor = tops(world.getBlockState(at), at.getX(), at.getY(), at.getZ()).getFirst();
            p.setPos((floor.minX + floor.maxX) / 2, floor.maxY, (floor.minZ + floor.maxZ) / 2);
            var v = p.getDeltaMovement();
            String[] state = {bits(p.getX()), bits(p.getY()), bits(p.getZ()), bits(v.x), bits(v.y), bits(v.z), "1", "0", "0"};
            command.addAll(List.of("--from", String.join(",", state), "--to",
                    leg.to().getX() + "," + leg.to().getY() + "," + leg.to().getZ()));
        }
        var child = new ProcessBuilder(command)
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        List<String> lines;
        try (var reader = child.inputReader()) {
            lines = reader.lines().toList();
            child.waitFor();
        } finally {
            child.destroy();
        }
        var actions = route.split(",");
        float yaw = 0, pitch = 0;
        for (int i = 0; i < actions.length; ++i) {
            int end = 0;
            while (end < actions[i].length() && "wasdrjcx".indexOf(actions[i].charAt(end)) >= 0) end++;
            String[] view = (actions[i].substring(end) + "/").split("/", 3);
            if (!view[0].isEmpty()) yaw = Float.parseFloat(view[0]);
            if (!view[1].isEmpty()) pitch = Float.parseFloat(view[1]);
            world.step(p, yaw, pitch, actions[i].substring(0, end));
            boolean reached = reached(p, goal);
            if (winner && reached != (i + 1 == actions.length)) throw new AssertionError(file + " " + route);
            var v = p.getDeltaMovement();
            int pose = p.getPose() == Pose.STANDING ? 0 : p.getPose() == Pose.CROUCHING ? 1 : 2;
            String expected = (i + 1) + " " + doubleToRawLongBits(p.getX()) + " " + doubleToRawLongBits(p.getY())
                    + " " + doubleToRawLongBits(p.getZ()) + " " + doubleToRawLongBits(v.x)
                    + " " + doubleToRawLongBits(v.y) + " " + doubleToRawLongBits(v.z)
                    + " " + (p.onGround() ? 1 : 0) + " " + (p.isSprinting() ? 1 : 0)
                    + " " + (p.horizontalCollision && !p.minorHorizontalCollision ? 1 : 0) + " " + (reached ? 1 : 0)
                    + " " + (p.isShiftKeyDown() ? 1 : 0) + ":" + pose + ":" + (p.isSwimming() ? 1 : 0) + ":"
                    + (p.isEyeInFluid(FluidTags.WATER) ? 1 : 0) + ":" + (wet(p) ? 1 : 0) + ":" + wait(p) + ":" + doubleToRawLongBits(p.fallDistance);
            // Stride stops early if it thinks a jump starts in the air.
            String found = i < lines.size() ? lines.get(i) : "nothing";
            if (!found.startsWith(expected + ":")) {
                throw new AssertionError(file + " " + route + "\nvanilla " + expected + "\n stride " + found);
            }
        }
        return actions.length;
    }
}
