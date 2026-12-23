package com.nettarion.stride.oracle;

import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;

// Print a course file's shape line for each named block state.
public final class ShapeLines {
    public static void main(String[] names) throws Exception {
        var out = System.out;
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        for (String name : names) out.println("shape " + name + " " + Geometry.describe(Geometry.parse(name)));
    }
}
