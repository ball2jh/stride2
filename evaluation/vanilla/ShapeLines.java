package com.nettarion.stride.oracle;

// Print a course file's shape line for each named block state.
public final class ShapeLines {
    public static void main(String[] names) throws Exception {
        var out = System.out;
        Geometry.boot();
        for (String name : names) out.println("shape " + name + " " + Geometry.describe(Geometry.parse(name)));
    }
}
