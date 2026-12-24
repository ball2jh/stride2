package com.nettarion.stride.oracle;

import com.mojang.brigadier.exceptions.CommandSyntaxException;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.core.Direction.Axis;
import net.minecraft.core.RegistryAccess;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;
import net.minecraft.server.packs.PackType;
import net.minecraft.server.packs.repository.ServerPacksSource;
import net.minecraft.server.packs.resources.MultiPackResourceManager;
import net.minecraft.tags.TagLoader;
import net.minecraft.tags.BlockTags;
import net.minecraft.tags.FluidTags;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.BubbleColumnBlock;
import net.minecraft.world.level.block.FenceGateBlock;
import net.minecraft.world.level.block.IceBlock;
import net.minecraft.world.level.block.LadderBlock;
import net.minecraft.world.level.block.LiquidBlock;
import net.minecraft.world.level.block.Portal;
import net.minecraft.world.level.block.ScaffoldingBlock;
import net.minecraft.world.level.block.TrapDoorBlock;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

// What Minecraft's blocks do to a player, as Stride's course files write it.
public final class Geometry {
    // Start the game's registries, with the tags a server would send.
    static void boot() {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        var packs = new MultiPackResourceManager(PackType.SERVER_DATA,
                List.of(ServerPacksSource.createVanillaPackSource().fullResources()));
        TagLoader.loadTagsForExistingRegistries(packs, RegistryAccess.fromRegistryOfRegistries(BuiltInRegistries.REGISTRY))
                .forEach(net.minecraft.core.Registry.PendingTags::apply);
    }

    record Block(int x, int y, int z, BlockState state) {}

    static BlockState parse(String name) throws CommandSyntaxException {
        return BlockStateParser.parseForBlock(BuiltInRegistries.BLOCK, name, false).blockState();
    }

    public static String name(BlockState state) {
        return BlockStateParser.serialize(state).replace("minecraft:", "");
    }

    private static VoxelShape shape(BlockState state) {
        return state.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO, CollisionContext.empty());
    }

    private static final VoxelShape SNOW = Shapes.box(0, 0, 0, 1, 0.9F, 1);
    private static final Direction[] SIDES = {
        Direction.NORTH, Direction.EAST, Direction.SOUTH, Direction.WEST, Direction.DOWN
    };

    // Grid lines, then boxes, in sixteenths of a block, then a word for each
    // way it differs from stone.
    public static String describe(BlockState state) {
        var block = state.getBlock();
        var shape = block == Blocks.POWDER_SNOW ? SNOW : shape(state);
        var words = new ArrayList<String>();
        if (shape.isEmpty()) {
            words.add("-");
        } else {
            var lines = new ArrayList<String>();
            for (double y : shape.getCoords(Axis.Y)) lines.add(sixteenths(y));
            words.add(String.join(",", lines));
        }
        boolean[] full = new boolean[SIDES.length];
        for (var b : shape.toAabbs()) {
            words.add(String.join(",", sixteenths(b.minX), sixteenths(b.minY), sixteenths(b.minZ),
                    sixteenths(b.maxX), sixteenths(b.maxY), sixteenths(b.maxZ)));
            boolean x = b.minX <= 0 && b.maxX >= 1, y = b.minY <= 0 && b.maxY >= 1, z = b.minZ <= 0 && b.maxZ >= 1;
            full[0] |= x && y && b.minZ <= 0;
            full[1] |= z && y && b.maxX >= 1;
            full[2] |= x && y && b.maxZ >= 1;
            full[3] |= z && y && b.minX <= 0;
            full[4] |= x && z && b.minY <= 0;
        }
        if (block.getFriction() != 0.6f) words.add("grip=" + block.getFriction());
        if (block.getSpeedFactor() != 1) words.add("pace=" + block.getSpeedFactor());
        if (block.getJumpFactor() != 1) words.add("spring=" + block.getJumpFactor());
        if (block.getBounceRestitution() != 0) words.add("bounce=" + block.getBounceRestitution());
        if (state.is(BlockTags.CLIMBABLE)) words.add("climb");
        if (state.is(BlockTags.FALL_DAMAGE_RESETTING)) words.add("soft");
        if (block == Blocks.LADDER) words.add("ladder=" + state.getValue(LadderBlock.FACING));
        if (block instanceof TrapDoorBlock && state.getValue(TrapDoorBlock.OPEN)) {
            words.add("hatch=" + state.getValue(TrapDoorBlock.FACING));
        }
        var fluid = state.getFluidState();
        if (!fluid.isEmpty()) {
            words.add((fluid.is(FluidTags.LAVA) ? "lava=" : "water=")
                    + (fluid.isSource() ? "source" : fluid.isFalling() ? "falling" : "" + fluid.getAmount()));
        }
        if (block == Blocks.WATER || block == Blocks.BUBBLE_COLUMN) words.add("pool");
        if (block == Blocks.SLIME_BLOCK) words.add("slime");
        if (block == Blocks.HONEY_BLOCK) words.add("honey");
        if (block == Blocks.COBWEB) words.add("web");
        if (block == Blocks.SWEET_BERRY_BUSH) words.add("bush");
        if (block == Blocks.POWDER_SNOW) words.add("snow");
        if (block == Blocks.SCAFFOLDING) {
            boolean loose = state.getValue(ScaffoldingBlock.BOTTOM) && state.getValue(ScaffoldingBlock.DISTANCE) != 0;
            words.add(loose ? "scaffold=bottom" : "scaffold");
        }
        if (block == Blocks.BUBBLE_COLUMN) {
            words.add(state.getValue(BubbleColumnBlock.DRAG_DOWN) ? "bubbles=down" : "bubbles=up");
        }
        // Whether flowing water sweeps it away or stops at it.
        boolean washed = state.is(BlockTags.WASHED_AWAY_BY_FLUIDS);
        boolean plain = block == Blocks.COBWEB || block == Blocks.SWEET_BERRY_BUSH || block == Blocks.POWDER_SNOW
                || block == Blocks.SCAFFOLDING || block instanceof LiquidBlock;
        if (washed && !plain && (!shape.isEmpty() || words.size() > 1)) words.add("washed");
        if (!washed && shape.isEmpty() && fluid.isEmpty()) words.add("dry");
        if (state.is(BlockTags.FENCES)) words.add("fence");
        if (state.is(BlockTags.WALLS) || block instanceof FenceGateBlock) words.add("wall");
        // Which sides stop falling water is mostly plain from the shape.
        var sides = new StringBuilder();
        boolean same = true;
        for (int i = 0; i < SIDES.length; i++) {
            boolean sturdy = state.isFaceSturdy(EmptyBlockGetter.INSTANCE, BlockPos.ZERO, SIDES[i])
                    && !(i < 4 && block instanceof IceBlock);
            same &= sturdy == full[i];
            if (sturdy) sides.append("neswd".charAt(i));
        }
        if (!same) words.add("sides=" + (sides.isEmpty() ? "none" : sides));
        boolean dam = state.is(BlockTags.BLOCKS_FLUID_FLOW);
        if (dam != !shape.isEmpty()) words.add(dam ? "dam" : "dam=no");
        return String.join(" ", words);
    }

    public static final String STONE = "0,16 0,0,0,16,16,16";

    private static String sixteenths(double v) {
        double n = v * 16;
        if (n / 16 != v) throw new AssertionError(v);
        return n == Math.rint(n) ? Long.toString((long) n) : Double.toString(n);
    }

    // One state for each way a block can differ from stone and air, leaving out
    // those that depend on more than the state, and portals.
    static Collection<BlockState> all() {
        var found = new LinkedHashMap<String, BlockState>();
        for (var block : BuiltInRegistries.BLOCK) {
            boolean known = block == Blocks.SCAFFOLDING || block == Blocks.POWDER_SNOW;
            if (block.hasDynamicShape() && !known || block instanceof Portal) continue;
            for (var state : block.getStateDefinition().getPossibleStates()) {
                String text = describe(state);
                if (state.hasOffsetFunction() || text.equals(STONE) || text.startsWith("- dam") || text.equals("-")) continue;
                found.putIfAbsent(text, state);
            }
        }
        return found.values();
    }

    static String course(List<Block> blocks, Check.Stone goal) {
        var text = new StringBuilder("start 0 0 0\n");
        blocks.stream().map(Block::state).distinct().filter(s -> !describe(s).equals(STONE))
                .forEach(s -> text.append("shape ").append(name(s)).append(' ').append(describe(s)).append('\n'));
        for (var b : blocks) {
            String kind = describe(b.state()).equals(STONE) ? "stone" : name(b.state());
            text.append("%s %d %d %d%n".formatted(kind, b.x(), b.y(), b.z()));
        }
        return text.append("goal %d %d %d%n".formatted(goal.x(), goal.y(), goal.z())).toString();
    }
}
