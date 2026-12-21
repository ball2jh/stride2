package com.nettarion.stride.oracle;

import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import net.minecraft.SharedConstants;
import net.minecraft.server.Bootstrap;

// Arguments: planner binary, expected version, example courses, challenges.
public final class Check {
    record Stone(int x, int y, int z) {
        Stone(int x, int z) { this(x, 0, z); }
    }

    public static void main(String[] args) throws Exception {
        SharedConstants.tryDetectVersion();
        Bootstrap.bootStrap();
        String version = SharedConstants.getCurrentVersion().name();
        if (!version.equals(args[1])) throw new AssertionError("Unexpected Minecraft " + version);
        CheckCourse.run(args[0], Path.of(args[2]));
        CheckCourse.runChallenges(args[0], Path.of(args[3]));
        int jumps = rareContacts(args[0]) + sweep(args[0]);
        System.err.printf("Minecraft %s matched %d single jumps%n", version, jumps);
    }

    private static int rareContacts(String binary) throws Exception {
        // Grazing a face on tick 12 can change the displacement by less than 1e-7.
        var a = new Stone(1, 2);
        var b = new Stone(2, 2);
        int[] graze = {-45, -90, -90, -45, 0, 180, 0, 90, 135, 180, 135, 0};
        int cases = jump(binary, List.of(a), graze);
        cases += jump(binary, List.of(a, b), graze);
        cases += jump(binary, List.of(b), new int[]{-45, 0, 180, -135, -135, 0, 0, 0, -135, -45, 90, 0});
        cases += jump(binary, List.of(new Stone(1, -2)),
                new int[]{-135, 180, 0, -45, -45, 180, 180, 180, -45, -135, 90, 180});
        // Only the lower-X block intersects the player before the X move.
        int[] corner = {-45, -90, -90, 90, -135, 45, 90, -45, 45, 45, 180, -90};
        cases += jump(binary, List.of(a), corner);
        cases += jump(binary, List.of(a, b), corner);
        // Tiny motion vanishes near a collider and survives without one.
        int[] tiny = {0, 0, 0, -45, -45, 135, 0, 135, 90, -45, 135, -90};
        cases += jump(binary, List.of(new Stone(0, 60)), tiny);
        cases += jump(binary, List.of(new Stone(0, 2)), tiny);
        // Straddle the horizontal velocity cutoff.
        cases += jump(binary, List.of(new Stone(0, 60)), new int[]{0, 180, 180, 0, 180, 0, 180, 0, 180, 180, 180, 180});
        cases += jump(binary, List.of(new Stone(0, 60)), new int[]{0, 180, 180, 0, 180, 180, 0, 0, 180, 180, 180, 180});
        return cases;
    }

    // Every pair of launch and air headings against each nearby stone.
    private static int sweep(String binary) throws Exception {
        int cases = 0;
        List<Stone> floor = new ArrayList<>();
        for (int x = -3; x <= 3; x++) {
            for (int z = -3; z <= 3; z++) {
                floor.add(new Stone(x, z));
                cases += turns(binary, List.of(new Stone(x, z)));
            }
        }
        return cases + turns(binary, floor);
    }

    private static int turns(String binary, List<Stone> stones) throws Exception {
        int cases = 0;
        for (int launch = -135; launch <= 180; launch += 45) {
            for (int steer = -135; steer <= 180; steer += 45) cases += jump(binary, stones, new int[]{launch, steer});
        }
        return cases;
    }

    // Jump on tick one and hold sprint. The last heading holds through tick 12.
    private static int jump(String binary, List<Stone> stones, int[] yaws) throws Exception {
        var word = new StringBuilder();
        for (int t = 0; t < 12; t++) {
            int yaw = yaws[Math.min(t, yaws.length - 1)];
            word.append(Character.forDigit(Math.floorMod(yaw, 360) / 45 + (t == 0 ? 16 : 0), 32));
        }
        var goal = stones.getLast();
        var text = new StringBuilder("start 0 0 0\n");
        for (var b : stones.subList(0, stones.size() - 1)) text.append("stone %d %d %d%n".formatted(b.x, b.y, b.z));
        text.append("goal %d %d %d%n".formatted(goal.x, goal.y, goal.z));
        var file = Files.createTempFile("stride", ".course");
        try {
            Files.writeString(file, text);
            CheckCourse.compare(binary, file, JumpWorld.create(stones), goal, word.toString(), false);
        } finally {
            Files.delete(file);
        }
        return 1;
    }
}
