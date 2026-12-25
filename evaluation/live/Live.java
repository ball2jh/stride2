package com.nettarion.stride.live;

import java.io.BufferedReader;
import java.io.IOException;
import java.io.PrintWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.concurrent.CompletableFuture;
import com.nettarion.stride.oracle.Geometry;
import net.fabricmc.api.ClientModInitializer;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.server.MinecraftServer;
import net.minecraft.server.level.ServerPlayer;
import net.minecraft.world.Difficulty;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.GameType;
import net.minecraft.world.level.LevelSettings;
import net.minecraft.world.level.WorldDataConfiguration;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.gamerules.GameRules;
import net.minecraft.world.level.levelgen.WorldDimensions;
import net.minecraft.world.level.levelgen.WorldOptions;
import net.minecraft.world.level.levelgen.presets.WorldPresets;

import static java.lang.Double.doubleToRawLongBits;

/**
 * Plays courses in the real client, against a real server. Either it follows
 * recorded routes and reports the first tick on which the game disagrees with
 * the planner, or it asks the pilot for each tick's keys. It only presses keys
 * and turns the view. Minecraft moves the player.
 */
public final class Live implements ClientModInitializer {
    record Input(String keys, float yaw, float pitch, long[] state, boolean ground) {}

    /** `later` holds what changes once the player comes near any of it. */
    record Course(String name, Map<BlockPos, BlockState> blocks, BlockPos goal, List<Input> route,
            Map<BlockPos, BlockState> later, double sight) {
        // Water that comes, or that a change may set free, needs a world that runs.
        boolean flows() {
            return later.values().stream().anyMatch(s -> !s.getFluidState().isEmpty())
                    || !later.isEmpty() && blocks.values().stream().anyMatch(s -> !s.getFluidState().isEmpty());
        }
    }

    private enum Phase { LOADING, BUILDING, SETTLING, RUNNING, DONE }

    private static final String PLAN = System.getProperty("stride.plan");
    // Set to let the pilot decide instead of following the recorded route.
    private static final String PILOT = System.getProperty("stride.pilot", "");
    private static final boolean DAMAGE = Boolean.getBoolean("stride.damage");
    public static final float RATE = Float.parseFloat(System.getProperty("stride.rate", "20"));
    // Give up on a course that does not appear within this many ticks.
    private static final int PATIENCE = 400;

    private static final List<Path> files = new ArrayList<>();
    private static PrintWriter report;
    // Every change the client heard of, to hold against a forecast.
    private static PrintWriter heard;
    // All that the pilot was told.
    private static PrintWriter trace;
    private static Phase phase = Phase.LOADING;
    private static Course course;
    private static Map<BlockPos, BlockState> old = Map.of();
    private static CompletableFuture<Void> building;
    private static int next, waited, tick, matched;
    private static Process pilot;
    private static BufferedReader keys;
    private static int blind, surprises;
    // Blocks that changed since the pilot last heard, and names it knows.
    private static final Map<BlockPos, BlockState> changes = new LinkedHashMap<>();
    private static final Set<String> named = new HashSet<>();
    private static boolean sprung;
    // Cells that water reached.
    private static final Set<BlockPos> spilled = java.util.concurrent.ConcurrentHashMap.newKeySet();
    // Hit the player every so many ticks.
    private static final int HIT = Integer.getInteger("stride.hit", 0);
    // Stand still for this many ticks and only note what changes.
    private static final int RECORD = Integer.getInteger("stride.record", 0);
    private static boolean sprinted;
    // Ticks since a teleport arrived. The server repeats one it thinks was
    // lost, and a repeat arriving late would spoil a run.
    private static int quiet;
    private static boolean reached;
    private static String differs;
    private static final List<String> writes = new ArrayList<>();

    @Override
    public void onInitializeClient() {
        try {
            for (String line : Files.readAllLines(Path.of(System.getProperty("stride.courses")))) {
                files.add(Path.of(line));
            }
            heard = new PrintWriter(Files.newBufferedWriter(Path.of(System.getProperty("stride.report") + ".changes")));
            trace = new PrintWriter(Files.newBufferedWriter(Path.of(System.getProperty("stride.report") + ".trace")), true);
            report = new PrintWriter(Files.newBufferedWriter(Path.of(System.getProperty("stride.report"))), true);
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
    }

    public static void game(Minecraft game) {
        if (phase == Phase.LOADING) {
            if (game.level == null && game.isGameLoadFinished() && waited++ == 40) {
                game.createWorldOpenFlows().createFreshLevel("live", new LevelSettings("live", GameType.SURVIVAL,
                                new LevelSettings.DifficultySettings(Difficulty.NORMAL, false, false), true,
                                WorldDataConfiguration.DEFAULT),
                        new WorldOptions(0, false, false), Live::flat, game.gui.screen());
            }
            // By now the teleport of joining has arrived too.
            if (game.player != null && game.player.tickCount > 20 && game.getSingleplayerServer() != null) begin(game);
        }
    }

    // Its ground lies at -61, below every course.
    private static WorldDimensions flat(HolderLookup.Provider data) {
        return data.lookupOrThrow(Registries.WORLD_PRESET).getOrThrow(WorldPresets.FLAT).value().createWorldDimensions();
    }

    private static void begin(Minecraft game) {
        release(game);
        if (next == files.size()) {
            phase = Phase.DONE;
            report.close();
            // Nothing here is worth saving, and an orderly exit can hang.
            Runtime.getRuntime().halt(0);
            return;
        }
        try {
            course = read(files.get(next++));
        } catch (Exception e) {
            throw new IllegalStateException(e);
        }
        var blocks = course.blocks;
        var last = old;
        old = new HashMap<>(blocks);
        old.putAll(course.later);
        var server = game.getSingleplayerServer();
        building = CompletableFuture.runAsync(() -> build(server, last, blocks), server);
        phase = Phase.BUILDING;
        waited = 0;
    }

    private static void build(MinecraftServer server, Map<BlockPos, BlockState> last,
            Map<BlockPos, BlockState> blocks) {
        var level = server.overworld();
        var rules = level.getGameRules();
        rules.set(GameRules.SPAWN_MOBS, false, server);
        rules.set(GameRules.ADVANCE_WEATHER, false, server);
        rules.set(GameRules.IMMEDIATE_RESPAWN, true, server);
        rules.set(GameRules.FALL_DAMAGE, DAMAGE, server);
        rules.set(GameRules.RANDOM_TICK_SPEED, 0, server);
        server.tickRateManager().setTickRate(RATE);
        // Water stays put and nothing drops off. Players move all the same.
        server.tickRateManager().setFrozen(true);
        // Keep every state as given. Fences would otherwise join up.
        int flags = Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE;
        for (var p : last.keySet()) level.setBlock(p, Blocks.AIR.defaultBlockState(), flags);
        for (var p : spilled) level.setBlock(p, Blocks.AIR.defaultBlockState(), flags);
        spilled.clear();
        blocks.forEach((p, state) -> level.setBlock(p, state, flags));
        ServerPlayer player = server.getPlayerList().getPlayers().getFirst();
        place(player);
    }

    private static void place(ServerPlayer player) {
        player.setHealth(player.getMaxHealth());
        player.getFoodData().setFoodLevel(20);
        player.getFoodData().setSaturation(20);
        player.teleportTo(0.5, 1, 0.5);
        player.fallDistance = 0;
    }

    // The client has every nearby block, and the player stands still at the start.
    private static boolean settled(LocalPlayer player) {
        if (player.getX() != 0.5 || player.getY() != 1 || player.getZ() != 0.5 || !player.onGround()) return false;
        var v = player.getDeltaMovement();
        if (v.x != 0 || v.z != 0 || player.isSprinting()) return false;
        for (var b : course.blocks.entrySet()) {
            var p = b.getKey();
            if (Math.abs(p.getX()) < 100 && Math.abs(p.getZ()) < 100
                    && !player.level().getBlockState(p).equals(b.getValue())) return false;
        }
        return true;
    }

    public static void before(LocalPlayer player) {
        var game = Minecraft.getInstance();
        if (phase == Phase.BUILDING && building.isDone()) {
            building.join();
            phase = Phase.SETTLING;
            waited = quiet = 0;
        }
        if (phase == Phase.SETTLING) {
            if (++waited > PATIENCE) {
                tick = matched = 0;
                reached = false;
                writes.clear();
                differs = "never settled at " + player.position() + " ground " + player.onGround();
                finish(game);
                return;
            }
            // The first move keeps the speed from before. Repeat it once at rest.
            if (++quiet > 20 && !settled(player)) {
                quiet = 0;
                var server = game.getSingleplayerServer();
                server.execute(() -> place(server.getPlayerList().getPlayers().getFirst()));
            }
            if (quiet > 10 && settled(player)) {
                phase = Phase.RUNNING;
                tick = matched = 0;
                reached = false;
                differs = null;
                writes.clear();
                sprinted = false;
                changes.clear();
                sprung = course.later.isEmpty();
                if (!PILOT.isEmpty()) hire();
            }
        }
        if (phase == Phase.RUNNING && RECORD > 0) {
            spring(game, player, new StringBuilder());
        } else if (phase == Phase.RUNNING && !PILOT.isEmpty()) {
            ask(game, player);
        } else if (phase == Phase.RUNNING) {
            var input = course.route.get(tick);
            player.setYRot(input.yaw);
            player.setXRot(input.pitch);
            press(game, input.keys);
        } else {
            release(game);
        }
    }

    public static void after(LocalPlayer player) {
        if (phase != Phase.RUNNING) return;
        var game = Minecraft.getInstance();
        sprinted = player.isSprinting();
        if (RECORD > 0) {
            if (++tick == RECORD) {
                matched = tick;
                finish(game);
            }
            return;
        }
        if (!PILOT.isEmpty()) {
            tick++;
            reached = arrived(player);
            if (reached || player.getY() < -55 || tick > 3 * course.route.size() + 400) {
                pilot.destroy();
                differs = "blind " + blind + " surprises " + surprises;
                matched = tick;
                finish(game);
            }
            return;
        }
        var input = course.route.get(tick++);
        var v = player.getDeltaMovement();
        double[] now = {player.getX(), player.getY(), player.getZ(), v.x, v.y, v.z};
        boolean same = player.onGround() == input.ground;
        for (int i = 0; i < 6; i++) same &= doubleToRawLongBits(now[i]) == input.state[i];
        if (same && differs == null) {
            matched++;
        } else if (differs == null) {
            var want = new StringBuilder();
            for (long bits : input.state) want.append(Double.longBitsToDouble(bits)).append(' ');
            differs = "tick " + tick + " expected " + want + input.ground + " got "
                    + java.util.Arrays.toString(now) + ' ' + player.onGround();
        }
        reached |= arrived(player);
        if (tick == course.route.size()) finish(game);
    }

    private static boolean arrived(LocalPlayer player) {
        var g = course.goal;
        // The goal may be a slab or a pane. Only its highest part counts.
        var shape = course.blocks.get(g).getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO);
        return player.onGround() && shape.toAabbs().stream().filter(b -> b.maxY == shape.max(Direction.Axis.Y))
                .map(b -> b.move(g)).anyMatch(b -> Math.abs(player.getY() - b.maxY) < 1e-6
                        && player.getX() > b.minX - 0.3 && player.getX() < b.maxX + 0.3
                        && player.getZ() > b.minZ - 0.3 && player.getZ() < b.maxZ + 0.3);
    }

    private static void hire() {
        try {
            pilot = new ProcessBuilder(PILOT, "live", course.name, "" + (int) RATE)
                    .redirectError(ProcessBuilder.Redirect.INHERIT).start();
            keys = pilot.inputReader();
            blind = surprises = 0;
            named.clear();
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }

    /** The client's copy of a block changed. */
    public static void changed(BlockPos pos, BlockState state) {
        if (phase == Phase.RUNNING) {
            changes.put(pos, state);
            spilled.add(pos);
        }
    }

    // The world changes once the player is near, and the pilot hears of it when
    // the client does.
    private static void spring(Minecraft game, LocalPlayer player, StringBuilder line) {
        var server = game.getSingleplayerServer();
        if (!sprung && course.later.keySet().stream().anyMatch(p ->
                Math.hypot(p.getX() + 0.5 - player.getX(), p.getZ() + 0.5 - player.getZ()) < course.sight)) {
            sprung = true;
            var later = course.later;
            boolean flows = course.flows();
            int flags = flows ? Block.UPDATE_ALL : Block.UPDATE_CLIENTS | Block.UPDATE_KNOWN_SHAPE;
            server.execute(() -> {
                if (flows) server.tickRateManager().setFrozen(false);
                later.forEach((p, state) -> server.overworld().setBlock(p, state, flags));
            });
        }
        if (HIT > 0 && tick > 0 && tick % HIT == 0) {
            double angle = tick * 2.4;
            server.execute(() -> {
                var hit = server.getPlayerList().getPlayers().getFirst();
                hit.knockback(0.4, -Math.sin(angle), -Math.cos(angle), hit.damageSources().generic(), 0);
                hit.syncVelocity = true;
            });
        }
        changes.forEach((p, state) -> {
            String looks = Geometry.describe(state), name = Geometry.name(state);
            if (looks.equals(Geometry.STONE)) name = "stone";
            else if (looks.equals("-")) name = "air";
            else if (named.add(name)) line.append("shape ").append(name).append(' ').append(looks).append('\n');
            line.append(name).append(' ').append(p.getX()).append(' ').append(p.getY()).append(' ').append(p.getZ())
                    .append('\n');
        });
        if (heard != null && !changes.isEmpty()) {
            changes.forEach((p, state) -> heard.printf("%s %d %s %d %d %d%n", course.name, tick,
                    Geometry.name(state), p.getX(), p.getY(), p.getZ()));
            heard.flush();
        }
        changes.clear();
    }

    // Say exactly where the player is. Hear what to press now.
    private static void ask(Minecraft game, LocalPlayer player) {
        var v = player.getDeltaMovement();
        var line = new StringBuilder();
        spring(game, player, line);
        for (double d : new double[] {player.getX(), player.getY(), player.getZ(), v.x, v.y, v.z}) {
            line.append(doubleToRawLongBits(d)).append(' ');
        }
        line.append(player.onGround() ? "1 " : "0 ").append(player.isSprinting() ? "1 " : "0 ")
                .append(player.horizontalCollision && !player.minorHorizontalCollision ? "1\n" : "0\n");
        try {
            for (String said : line.toString().split("\n")) trace.println(course.name + " " + tick + " " + said);
            pilot.outputWriter().write(line.toString());
            pilot.outputWriter().flush();
            String[] words = keys.readLine().split(" ");
            String held = words[0].replaceAll("[^a-z].*", "");
            String[] view = (words[0].substring(held.length()) + "/").split("/", 3);
            player.setYRot(view[0].isEmpty() ? 0 : Float.parseFloat(view[0]));
            player.setXRot(view[1].isEmpty() ? 0 : Float.parseFloat(view[1]));
            press(game, held);
            if (words[1].equals("-1")) blind++;
            if (words[2].equals("1")) surprises++;
        } catch (IOException e) {
            throw new IllegalStateException(e);
        }
    }

    private static void finish(Minecraft game) {
        report.printf("%s\t%d\t%d\t%s\t%s\t%s%n", course.name, course.route.size(), matched,
                reached ? "reached" : "missed", differs == null ? "-" : differs, writes.isEmpty() ? "-" : writes);
        begin(game);
    }

    /** A teleport reached the client. */
    public static void moved() {
        quiet = 0;
        wrote(-1, "place");
    }

    /** The server repeats the player's own flags back, a little late. */
    public static void told(int id) {
        var game = Minecraft.getInstance();
        if (phase != Phase.RUNNING || !game.isSameThread() || game.player.isSprinting() == sprinted) return;
        wrote(id, "sprint " + !sprinted);
    }

    /** Something the server sent changed the player, or could have. */
    public static void wrote(int id, String what) {
        var game = Minecraft.getInstance();
        if (phase != Phase.RUNNING || !game.isSameThread()) return;
        if (id >= 0 && id != game.player.getId()) return;
        writes.add("after " + tick + ": " + what);
    }

    private static void press(Minecraft game, String held) {
        var keys = game.options;
        KeyMapping[] all = {keys.keyUp, keys.keyDown, keys.keyLeft, keys.keyRight, keys.keySprint, keys.keyJump};
        for (int i = 0; i < 6; i++) all[i].setDown(held.indexOf("wsadrj".charAt(i)) >= 0);
        keys.keyShift.setDown(held.indexOf('c') >= 0);
    }

    private static void release(Minecraft game) {
        press(game, "");
    }

    // A course file, and what the planner expects on every tick of its route.
    private static Course read(Path file) throws Exception {
        var blocks = new HashMap<BlockPos, BlockState>();
        var shapes = new HashMap<String, BlockState>();
        BlockPos goal = null;
        String route = null;
        var later = new HashMap<BlockPos, BlockState>();
        double sight = 5;
        for (String line : Files.readAllLines(file)) {
            if (line.startsWith("# best ") && !line.equals("# best unknown")) route = line.split(" ")[3];
            String text = line.split("#", 2)[0].trim();
            if (text.isEmpty()) continue;
            String[] parts = text.split("\\s+");
            if (parts[0].equals("later")) {
                var p = new BlockPos(Integer.parseInt(parts[2]), Integer.parseInt(parts[3]), Integer.parseInt(parts[4]));
                later.put(p, parts[1].equals("air") ? Blocks.AIR.defaultBlockState()
                        : shapes.getOrDefault(parts[1], Blocks.STONE.defaultBlockState()));
                continue;
            }
            if (parts[0].equals("sight")) {
                sight = Double.parseDouble(parts[1]);
                continue;
            }
            if (parts[0].equals("shape")) {
                shapes.put(parts[1], BlockStateParser.parseForBlock(BuiltInRegistries.BLOCK, parts[1], false).blockState());
                continue;
            }
            boolean goes = parts[0].equals("goal");
            // The goal may have a shape of its own.
            if (goes && shapes.containsKey(parts[1])) parts = Arrays.copyOfRange(parts, 1, parts.length);
            int[] v = new int[parts.length - 1];
            for (int i = 0; i < v.length; i++) v[i] = Integer.parseInt(parts[i + 1]);
            int far = v.length - 3;
            var state = shapes.getOrDefault(parts[0], Blocks.STONE.defaultBlockState());
            for (var p : BlockPos.betweenClosed(v[0], v[1], v[2], v[far], v[far + 1], v[far + 2])) {
                blocks.put(p.immutable(), state);
            }
            if (goes) goal = new BlockPos(v[0], v[1], v[2]);
        }
        // A course that changes has none.
        if (route == null) return new Course(file.toString(), blocks, goal, List.of(), later, sight);
        var process = new ProcessBuilder(PLAN, file.toString(), "--replay", route)
                .redirectError(ProcessBuilder.Redirect.INHERIT).start();
        var expected = new String(process.getInputStream().readAllBytes()).lines().toList();
        if (process.waitFor() != 0) throw new IllegalStateException("Cannot replay " + file);
        String[] words = route.split(",");
        var inputs = new ArrayList<Input>();
        float yaw = 0, pitch = 0;
        for (int t = 0; t < words.length; t++) {
            String keys = words[t].replaceAll("[^a-z].*", "");
            String[] view = (words[t].substring(keys.length()) + "/").split("/", 3);
            if (!view[0].isEmpty()) yaw = Float.parseFloat(view[0]);
            if (!view[1].isEmpty()) pitch = Float.parseFloat(view[1]);
            String[] parts = expected.get(t).split(" ");
            long[] state = new long[6];
            for (int i = 0; i < 6; i++) state[i] = Long.parseLong(parts[i + 1]);
            inputs.add(new Input(keys, yaw, pitch, state, parts[7].equals("1")));
        }
        return new Course(file.toString(), blocks, goal, inputs, later, sight);
    }
}
