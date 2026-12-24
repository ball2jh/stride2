package com.nettarion.stride.live.mixin;

import com.nettarion.stride.live.Live;
import net.minecraft.client.multiplayer.ClientLevel;
import net.minecraft.core.BlockPos;
import net.minecraft.world.level.block.state.BlockState;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

// Every block that the server says has changed.
@Mixin(ClientLevel.class)
abstract class BlockChange {
    @Inject(method = "setServerVerifiedBlockState", at = @At("RETURN"))
    private void stride$changed(BlockPos pos, BlockState state, int flags, CallbackInfo done) {
        Live.changed(pos.immutable(), state);
    }
}
