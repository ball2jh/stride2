package com.nettarion.stride.live.mixin;

import com.nettarion.stride.live.Live;
import net.minecraft.client.Minecraft;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfoReturnable;

@Mixin(Minecraft.class)
abstract class GameTick {
    @Inject(method = "tick", at = @At("HEAD"))
    private void stride$tick(CallbackInfo done) {
        Live.game((Minecraft) (Object) this);
    }

    // The client follows a slow server but never a fast one. Ticks stay the
    // same, only the wait between them shrinks.
    @Inject(method = "getTickTargetMillis", at = @At("RETURN"), cancellable = true)
    private void stride$rate(float usual, CallbackInfoReturnable<Float> millis) {
        if (Live.RATE > 20) millis.setReturnValue(1000 / Live.RATE);
    }
}
