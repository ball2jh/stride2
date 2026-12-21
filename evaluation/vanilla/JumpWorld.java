package com.nettarion.stride.oracle;

import com.mojang.authlib.GameProfile;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.UUID;
import net.minecraft.client.Camera;
import net.minecraft.client.KeyMapping;
import net.minecraft.client.Minecraft;
import net.minecraft.client.MouseHandler;
import net.minecraft.client.CameraType;
import net.minecraft.client.OptionInstance;
import net.minecraft.client.Options;
import net.minecraft.client.ToggleKeyMapping;
import net.minecraft.client.gui.Gui;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.client.multiplayer.MultiPlayerGameMode;
import net.minecraft.client.multiplayer.PlayerInfo;
import net.minecraft.client.multiplayer.chat.ChatAbilities;
import net.minecraft.client.player.AbstractClientPlayer;
import net.minecraft.client.player.ItemActivation;
import net.minecraft.client.player.KeyboardInput;
import net.minecraft.client.player.LocalPlayer;
import net.minecraft.client.renderer.GameRenderer;
import net.minecraft.client.tutorial.Tutorial;
import net.minecraft.core.BlockPos;
import net.minecraft.core.HolderLookup;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.particles.ParticleOptions;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.core.registries.Registries;
import net.minecraft.data.registries.VanillaRegistries;
import net.minecraft.network.protocol.Packet;
import net.minecraft.sounds.SoundEvent;
import net.minecraft.sounds.SoundSource;
import net.minecraft.util.RandomSource;
import net.minecraft.world.attribute.EnvironmentAttributeSystem;
import net.minecraft.world.damagesource.DamageSources;
import net.minecraft.world.entity.Entity;
import net.minecraft.world.entity.player.Input;
import net.minecraft.world.level.BlockGetter;
import net.minecraft.world.level.Level;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.level.border.WorldBorder;
import net.minecraft.world.level.chunk.ChunkAccess;
import net.minecraft.world.level.chunk.status.ChunkStatus;
import net.minecraft.world.level.dimension.BuiltinDimensionTypes;
import net.minecraft.world.level.entity.TransientEntitySectionManager;
import net.minecraft.world.level.material.FluidState;
import net.minecraft.world.phys.AABB;

// Only the client shell is headless. Vanilla owns keyboard handling, the player,
// collision shapes and the entire tick. Uninitialized services fail on use.
final class JumpWorld extends ClientLevel {
    private static final HolderLookup.Provider REGISTRIES = VanillaRegistries.createWorldLookup();
    private static final Options KEYS = keys();
    private Set<Long> stones;
    private WorldBorder border;

    private JumpWorld() {
        super(null, null, null, null, 0, 0, null, 0);
        throw new AssertionError();
    }

    static JumpWorld create(List<CheckJump.Stone> stones) {
        var world = blank(JumpWorld.class);
        world.stones = new HashSet<>();
        for (var b : stones) world.stones.add(BlockPos.asLong(b.x(), b.y(), b.z()));
        world.border = new WorldBorder();
        set(world, Level.class, "registryAccess", RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY));
        set(world, Level.class, "dimensionTypeRegistration",
                REGISTRIES.lookupOrThrow(Registries.DIMENSION_TYPE).getOrThrow(BuiltinDimensionTypes.OVERWORLD));
        set(world, Level.class, "random", RandomSource.create(0));
        set(world, Level.class, "soundSeedGenerator", RandomSource.create(1));
        set(world, Level.class, "damageSources", new DamageSources(REGISTRIES));
        set(world, ClientLevel.class, "environmentAttributes", EnvironmentAttributeSystem.builder().build());
        set(world, ClientLevel.class, "entityStorage", new TransientEntitySectionManager<>(Entity.class, null));
        set(world, ClientLevel.class, "dragonParts", List.of());
        return world;
    }

    private static final class Offline extends ClientPacketListener {
        private Offline() { super(null, null, null); }
        @Override public void send(Packet<?> packet) {}
    }

    LocalPlayer spawn() {
        return spawn(blank(Minecraft.class));
    }

    private LocalPlayer spawn(Minecraft game) {
        set(game, Minecraft.class, "gui", blank(Gui.class));
        set(game, Minecraft.class, "tutorial", blank(Tutorial.class));
        set(game, Minecraft.class, "options", KEYS);
        var connection = blank(Offline.class);
        var profile = new GameProfile(new UUID(0, 1), "Stride");
        set(connection, ClientPacketListener.class, "localGameProfile", profile);
        set(connection, ClientPacketListener.class, "clientLoaded", true);
        game.gameMode = new MultiPlayerGameMode(game, connection);
        var player = new LocalPlayer(game, this, connection, null, null, Input.EMPTY,
                false, ChatAbilities.NO_RESTRICTIONS, new ItemActivation());
        game.player = player;
        player.setId(1);
        set(player, AbstractClientPlayer.class, "playerInfo", new PlayerInfo(profile, false));
        set(player, LocalPlayer.class, "ambientSoundHandlers", new ArrayList<>());
        var camera = blank(Camera.class);
        camera.setEntity(player);
        var renderer = blank(GameRenderer.class);
        set(renderer, GameRenderer.class, "mainCamera", camera);
        set(game, Minecraft.class, "gameRenderer", renderer);
        player.input = new KeyboardInput(KEYS);
        // LocalPlayer otherwise starts with auto-jump enabled until its first tick.
        set(player, LocalPlayer.class, "autoJumpEnabled", false);
        player.setPos(0.5, 1.0, 0.5);
        player.setOnGround(true);
        return player;
    }

    void step(LocalPlayer player, int yaw, boolean jump) {
        step(player, yaw, jump, false);
    }

    void step(LocalPlayer player, int yaw, boolean jump, boolean left) {
        step(player, (float) yaw, (left ? "wa" : "w") + (jump ? "rj" : "r"));
    }

    // Hold exactly the named keys for one tick. Any view angle is legal.
    void step(LocalPlayer player, float yaw, String held) {
        player.setYRot(yaw);
        player.setXRot(0);
        keyboard(player, held);
    }

    private void keyboard(LocalPlayer player, String held) {
        if (held.contains("j") && !player.onGround()) throw new AssertionError("Airborne jump");
        KEYS.keyUp.setDown(held.contains("w"));
        KEYS.keyDown.setDown(held.contains("s"));
        KEYS.keyLeft.setDown(held.contains("a"));
        KEYS.keyRight.setDown(held.contains("d"));
        KEYS.keySprint.setDown(held.contains("r"));
        KEYS.keyJump.setDown(held.contains("j"));
        tickNonPassenger(player);
    }

    // Inject the accumulated count at the boundary between GLFW and the
    // pinned client's own sensitivity, camera rotation and movement code.
    final class MouseRun {
        final LocalPlayer player;
        private final MouseHandler handler;
        private final java.lang.reflect.Field dx;
        private final java.lang.reflect.Method turn;

        MouseRun(double sensitivity, float yaw) throws ReflectiveOperationException {
            var option = blank(OptionInstance.class);
            set(option, OptionInstance.class, "value", sensitivity);
            set(KEYS, Options.class, "sensitivity", option);
            var game = blank(Minecraft.class);
            player = spawn(game);
            player.setYRot(yaw);
            player.setXRot(0);
            handler = new MouseHandler(game);
            dx = MouseHandler.class.getDeclaredField("accumulatedDX");
            turn = MouseHandler.class.getDeclaredMethod("turnPlayer", double.class);
            dx.setAccessible(true);
            turn.setAccessible(true);
        }

        void step(int count, String held) throws ReflectiveOperationException {
            dx.setDouble(handler, count);
            turn.invoke(handler, 0.05);
            keyboard(player, held);
        }
    }

    private static Options keys() {
        var options = blank(Options.class);
        set(options, Options.class, "autoJump", OptionInstance.createBoolean("options.autoJump", false));
        set(options, Options.class, "sprintWindow", new OptionInstance<>("options.sprintWindow",
                OptionInstance.noTooltip(), (label, ignored) -> label, new OptionInstance.IntRange(0, 10),
                0, OptionInstance.NO_ACTION));
        set(options, Options.class, "invertXMouse", OptionInstance.createBoolean("x", false));
        set(options, Options.class, "invertYMouse", OptionInstance.createBoolean("y", false));
        set(options, Options.class, "cameraType", CameraType.FIRST_PERSON);
        var movement = KeyMapping.Category.MOVEMENT;
        set(options, Options.class, "keyUp", new KeyMapping("key.forward", 87, movement));
        set(options, Options.class, "keyLeft", new KeyMapping("key.left", 65, movement));
        set(options, Options.class, "keyDown", new KeyMapping("key.back", 83, movement));
        set(options, Options.class, "keyRight", new KeyMapping("key.right", 68, movement));
        set(options, Options.class, "keyJump", new KeyMapping("key.jump", 32, movement));
        set(options, Options.class, "keyShift", new ToggleKeyMapping("key.sneak", 340, movement, () -> false, true));
        set(options, Options.class, "keySprint", new ToggleKeyMapping("key.sprint", 341, movement, () -> false, true));
        return options;
    }

    @Override public BlockState getBlockState(BlockPos pos) {
        if (pos.getX() == 0 && pos.getY() == 0 && pos.getZ() == 0) return Blocks.STONE.defaultBlockState();
        if (stones.contains(pos.asLong())) return Blocks.STONE.defaultBlockState();
        return Blocks.AIR.defaultBlockState();
    }

    @Override public FluidState getFluidState(BlockPos pos) { return getBlockState(pos).getFluidState(); }
    @Override public boolean isClientSide() { return true; }
    @Override public boolean hasChunkAt(BlockPos pos) { return true; }
    @Override public int getMinY() { return -64; }
    @Override public int getHeight() { return 384; }
    @Override public WorldBorder getWorldBorder() { return border; }
    @Override public List<Entity> getPushableEntities(Entity pusher, AABB box) { return List.of(); }

    // The dry world has no fluid sections. Collisions must still query our blocks.
    @Override public ChunkAccess getChunk(int x, int z, ChunkStatus status, boolean load) { return null; }
    @Override public BlockGetter getChunkForCollisions(int x, int z) { return this; }

    @Override public void playLocalSound(double x, double y, double z, SoundEvent sound,
            SoundSource source, float volume, float pitch, boolean delay) { random.nextLong(); }
    @Override public void addParticle(ParticleOptions p, double x, double y, double z,
            double dx, double dy, double dz) {}
    @Override public void addParticle(ParticleOptions p, boolean force, boolean visible,
            double x, double y, double z, double dx, double dy, double dz) {}

    private static <T> T blank(Class<T> type) {
        try {
            var field = sun.misc.Unsafe.class.getDeclaredField("theUnsafe");
            field.setAccessible(true);
            return type.cast(((sun.misc.Unsafe) field.get(null)).allocateInstance(type));
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(type.getName(), e);
        }
    }

    private static void set(Object target, Class<?> owner, String name, Object value) {
        try {
            var field = owner.getDeclaredField(name);
            field.setAccessible(true);
            field.set(target, value);
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(owner.getName() + "." + name, e);
        }
    }
}
