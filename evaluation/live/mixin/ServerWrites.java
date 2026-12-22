package com.nettarion.stride.live.mixin;

import com.nettarion.stride.live.Live;
import net.minecraft.client.multiplayer.ClientPacketListener;
import net.minecraft.network.protocol.game.ClientboundPlayerPositionPacket;
import net.minecraft.network.protocol.game.ClientboundSetEntityDataPacket;
import net.minecraft.network.protocol.game.ClientboundSetEntityMotionPacket;
import net.minecraft.network.protocol.game.ClientboundSetHealthPacket;
import org.spongepowered.asm.mixin.Mixin;
import org.spongepowered.asm.mixin.injection.At;
import org.spongepowered.asm.mixin.injection.Inject;
import org.spongepowered.asm.mixin.injection.callback.CallbackInfo;

// The ways a server can change the player's movement.
@Mixin(ClientPacketListener.class)
abstract class ServerWrites {
    @Inject(method = "handleSetEntityMotion", at = @At("RETURN"))
    private void stride$motion(ClientboundSetEntityMotionPacket packet, CallbackInfo done) {
        Live.wrote(packet.id(), "speed " + packet.movement());
    }

    @Inject(method = "handleSetEntityData", at = @At("RETURN"))
    private void stride$data(ClientboundSetEntityDataPacket packet, CallbackInfo done) {
        Live.told(packet.id());
    }

    @Inject(method = "handleMovePlayer", at = @At("RETURN"))
    private void stride$place(ClientboundPlayerPositionPacket packet, CallbackInfo done) {
        Live.moved();
    }

    @Inject(method = "handleSetHealth", at = @At("RETURN"))
    private void stride$health(ClientboundSetHealthPacket packet, CallbackInfo done) {
        Live.wrote(-1, "health " + packet.getHealth());
    }
}
