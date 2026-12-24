package com.nettarion.stride.oracle;

import com.mojang.serialization.Dynamic;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashSet;
import java.util.List;
import java.util.Map;
import net.minecraft.SharedConstants;
import net.minecraft.core.BlockPos;
import net.minecraft.core.registries.BuiltInRegistries;
import net.minecraft.nbt.CompoundTag;
import net.minecraft.nbt.NbtOps;
import net.minecraft.nbt.NbtUtils;
import net.minecraft.nbt.Tag;
import net.minecraft.util.datafix.DataFixers;
import net.minecraft.util.datafix.fixes.BlockStateData;
import net.minecraft.util.datafix.fixes.References;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.block.state.BlockState;

// Turn blocks read from a save into course lines. Reads `section`, then a line
// for each block: x y z and either a number from before Minecraft 1.13, sixteen
// times its id plus its data, or a state. Fences and the like from those days
// join up here, as the game does when it opens such a save.
public final class MapBlocks {
    private static final int FLATTENED = 1451;

    public static void main(String[] args) throws Exception {
        var out = System.out;
        Geometry.boot();
        var in = new BufferedReader(new InputStreamReader(System.in));
        List<String[]> lines = null;
        for (String line; (line = in.readLine()) != null; ) {
            if (line.equals("section")) {
                if (lines != null) out.print(tried(lines));
                lines = new ArrayList<>();
            } else {
                lines.add(line.split(" "));
            }
        }
        if (lines != null) out.print(tried(lines));
    }

    private static String tried(List<String[]> lines) {
        try {
            return convert(lines);
        } catch (RuntimeException e) {
            return "section\nbad " + e + " at " + e.getStackTrace()[0] + "\n";
        }
    }

    private static final Map<String, BlockState> KNOWN = new HashMap<>();

    private static BlockState state(String word) {
        return KNOWN.computeIfAbsent(word, w -> {
            try {
                if (!Character.isDigit(w.charAt(0))) return Geometry.parse(w);
                Dynamic<Tag> old = BlockStateData.getTag(Integer.parseInt(w)).convert(NbtOps.INSTANCE);
                int now = SharedConstants.getCurrentVersion().dataVersion().version();
                var tag = DataFixers.getDataFixer().update(References.BLOCK_STATE, old, FLATTENED, now).getValue();
                return NbtUtils.readBlockState(BuiltInRegistries.BLOCK, (CompoundTag) tag);
            } catch (Exception e) {
                return null;
            }
        });
    }

    private static String convert(List<String[]> lines) {
        var blocks = new ArrayList<Geometry.Block>();
        var old = new ArrayList<Boolean>();
        for (var l : lines) {
            var state = state(l[3]);
            if (state == null) return "section\nbad " + l[3] + "\n";
            if (state.isAir()) continue;
            blocks.add(new Geometry.Block(Integer.parseInt(l[0]), Integer.parseInt(l[1]), Integer.parseInt(l[2]), state));
            old.add(Character.isDigit(l[3].charAt(0)));
        }
        var world = JumpWorld.of(blocks);
        // How sides look only matters to water.
        boolean dry = blocks.stream().allMatch(b -> b.state().getFluidState().isEmpty());
        var text = new StringBuilder("section\n");
        var shapes = new LinkedHashSet<String>();
        var places = new StringBuilder();
        for (int i = 0; i < blocks.size(); i++) {
            var b = blocks.get(i);
            var state = b.state();
            if (old.get(i)) {
                var joined = Block.updateFromNeighbourShapes(state, world, new BlockPos(b.x(), b.y(), b.z()));
                // Torches and carpets may lose their hold at the edge of a section.
                if (!joined.isAir()) state = joined;
            }
            if (state.hasOffsetFunction() && !Geometry.describe(state).startsWith("-")
                    || state.getBlock().hasDynamicShape() && state.getBlock() != Blocks.SCAFFOLDING
                            && state.getBlock() != Blocks.POWDER_SNOW) {
                text.append("bad ").append(Geometry.name(state)).append('\n');
            }
            String shape = Geometry.describe(state);
            if (shape.equals("-") || dry && shape.matches("-( dam| sides=\\w+)*")) continue;
            // The first name seen for a shape stands for them all.
            String own = Geometry.name(state);
            String name = shape.equals(Geometry.STONE) ? "stone" : NAMES.computeIfAbsent(shape, s -> own);
            if (!name.equals("stone")) shapes.add("shape " + name + " " + shape + "\n");
            places.append("%d %d %d %s%n".formatted(b.x(), b.y(), b.z(), name));
        }
        shapes.forEach(text::append);
        return text.append(places).toString();
    }

    private static final Map<String, String> NAMES = new HashMap<>();
}
