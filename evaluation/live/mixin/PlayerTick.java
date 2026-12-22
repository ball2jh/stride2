package com.nettarion.stride.live.mixin;

import com.nettarion.stride.live.Live;
import net.minecraft.client.player.LocalPlayer;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

@Mixin(LocalPlayer.class)
abstract class PlayerTick {
    @Inject(method = "tick", at = @At("HEAD"))
    private void stride$before(CallbackInfo done) {
        Live.before((LocalPlayer) (Object) this);
    }

    @Inject(method = "tick", at = @At("RETURN"))
    private void stride$after(CallbackInfo done) {
        Live.after((LocalPlayer) (Object) this);
    }
}
