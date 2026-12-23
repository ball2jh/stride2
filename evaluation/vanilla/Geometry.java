package com.nettarion.stride.oracle;

import com.mojang.brigadier.exceptions.CommandSyntaxException;
import java.util.ArrayList;
import java.util.Collection;
import java.util.LinkedHashMap;
import java.util.List;
import net.minecraft.commands.arguments.blocks.BlockStateParser;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction.Axis;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.world.level.EmptyBlockGetter;
import net.minecraft.world.level.block.state.BlockState;
import net.minecraft.world.phys.shapes.CollisionContext;
import net.minecraft.world.phys.shapes.Shapes;
import net.minecraft.world.phys.shapes.VoxelShape;

// The shapes Minecraft gives its blocks, as Stride's course files write them.
final class Geometry {
    record Block(int x, int y, int z, BlockState state) {}

    static BlockState parse(String name) throws CommandSyntaxException {
        return BlockStateParser.parseForBlock(BuiltInRegistries.BLOCK, name, false).blockState();
    }

    static String name(BlockState state) {
        return BlockStateParser.serialize(state).replace("minecraft:", "");
    }

    private static VoxelShape shape(BlockState state) {
        return state.getCollisionShape(EmptyBlockGetter.INSTANCE, BlockPos.ZERO, CollisionContext.empty());
    }

    // Grid lines, then boxes, in sixteenths of a block.
    static String describe(BlockState state) {
        var lines = new ArrayList<String>();
        for (double y : shape(state).getCoords(Axis.Y)) lines.add(sixteenths(y));
        var text = new StringBuilder(String.join(",", lines));
        for (var b : shape(state).toAabbs()) {
            text.append(' ').append(String.join(",", sixteenths(b.minX), sixteenths(b.minY), sixteenths(b.minZ),
                    sixteenths(b.maxX), sixteenths(b.maxY), sixteenths(b.maxZ)));
        }
        return text.toString();
    }

    private static String sixteenths(double v) {
        double n = v * 16;
        if (n / 16 != v) throw new AssertionError(v);
        return n == Math.rint(n) ? Long.toString((long) n) : Double.toString(n);
    }

    // Grip, speed, jumps and bounces like stone.
    private static boolean plain(net.minecraft.world.level.block.Block block) {
        return block.getFriction() == 0.6f && block.getSpeedFactor() == 1 && block.getJumpFactor() == 1
                && block.getBounceRestitution() == 0;
    }

    // One state for each solid shape that is not a full cube and depends on
    // nothing but the state.
    static Collection<BlockState> all() {
        var found = new LinkedHashMap<String, BlockState>();
        for (var block : BuiltInRegistries.BLOCK) {
            if (block.hasDynamicShape() || !plain(block)) continue;
            for (var state : block.getStateDefinition().getPossibleStates()) {
                if (state.hasOffsetFunction() || !state.getFluidState().isEmpty() || shape(state).isEmpty() || shape(state) == Shapes.block()) continue;
                found.putIfAbsent(describe(state), state);
            }
        }
        return found.values();
    }

    static String course(List<Block> blocks, Check.Stone goal) {
        var text = new StringBuilder("start 0 0 0\n");
        blocks.stream().map(Block::state).distinct().filter(s -> shape(s) != Shapes.block())
                .forEach(s -> text.append("shape ").append(name(s)).append(' ').append(describe(s)).append('\n'));
        for (var b : blocks) {
            String kind = shape(b.state()) == Shapes.block() ? "stone" : name(b.state());
            text.append("%s %d %d %d%n".formatted(kind, b.x(), b.y(), b.z()));
        }
        return text.append("goal %d %d %d%n".formatted(goal.x(), goal.y(), goal.z())).toString();
    }
}
