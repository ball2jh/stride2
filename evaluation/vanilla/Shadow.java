package com.nettarion.stride.oracle;

import java.nio.file.Files;
import java.nio.file.Path;
import net.minecraft.util.Mth;

// Independent checks for the two shadowing examples in FINDINGS.md.
public final class Shadow {
    public static void main(String[] args) throws Exception {
        // All nonnegative finite binary32 radians include the magnitudes
        // obtained after Minecraft converts an arbitrary finite view.
        double x = 990054839, z = -140681969;
        double best = 0;
        for (int i = 0; i < 0x7f800000; i++) {
            float a = Float.intBitsToFloat(i);
            double s = Mth.sin(a), c = Mth.cos(a);
            // Either sign of yaw and either strafe key.
            double left = Math.abs(s * (x - z)) + c * (x + z);
            double right = Math.abs(s * (x + z)) + c * (z - x);
            best = Math.max(best, Math.max(left, right));
        }
        double ratio = best / Math.sqrt(2 * (x * x + z * z));
        System.err.println("Maximum diagonal projection / nominal radius: " + ratio);
        if (!(ratio < 0.999999964)) throw new AssertionError(ratio);
        if (args.length == 0) return;

        Geometry.boot();
        var file = Path.of(args[1]);
        var layout = CheckRoutes.Layout.read(file);
        String prefix = Files.readString(Path.of(args[2])).strip();
        for (var word : new String[] {layout.route(), prefix}) {
            int ticks = CheckRoutes.compare(args[0], file, JumpWorld.of(layout.blocks()),
                    layout.goal(), word, word.equals(layout.route()));
            System.err.println("Minecraft matched " + ticks + " ticks");
        }
    }
}
