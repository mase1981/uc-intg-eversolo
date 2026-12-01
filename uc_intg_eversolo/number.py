"""
Eversolo number entities (display and knob brightness, Remote firmware 2.14.0+).

:copyright: (c) 2026 by Meir Miyara.
:license: MPL-2.0, see LICENSE for more details.
"""

import logging
from typing import Any

from ucapi import StatusCodes, number
from ucapi_framework import NumberEntity

from uc_intg_eversolo.config import EversoloConfig
from uc_intg_eversolo.device import EversoloDevice

_LOG = logging.getLogger(__name__)


class EversoloBrightnessNumber(NumberEntity):

    def __init__(
        self,
        device_config: EversoloConfig,
        device: EversoloDevice,
        key: str,
        label: str,
        maximum: int,
        step: int,
    ):
        self._device = device
        self._key = key
        self._maximum = maximum
        self._step = step
        super().__init__(
            f"number.{device_config.identifier}.{key}",
            f"{device_config.name} {label}",
            [],
            {number.Attributes.STATE: number.States.UNKNOWN, number.Attributes.VALUE: None},
            options={
                number.Options.MIN: 0,
                number.Options.MAX: maximum,
                number.Options.STEP: step,
                number.Options.DECIMALS: 0,
                number.Options.DISPLAY_MODE: number.DisplayMode.SLIDER,
            },
            cmd_handler=self._handle_command,
        )
        self.subscribe_to_device(device)

    def _current(self) -> int | None:
        if self._key == "display_brightness":
            return self._device.display_brightness
        return self._device.knob_brightness

    async def sync_state(self) -> None:
        if not self._device.device_reachable:
            self.update({number.Attributes.STATE: number.States.UNAVAILABLE})
            return
        self.update(
            {
                number.Attributes.STATE: number.States.ON,
                number.Attributes.VALUE: self._current(),
            }
        )

    async def _handle_command(
        self, entity: Any, cmd_id: str, params: dict[str, Any] | None = None, *_args: Any
    ) -> StatusCodes:
        params = params or {}
        current = self._current() or 0
        try:
            step = float(params.get("step") or self._step)
            if cmd_id == number.Commands.SET_VALUE and "value" in params:
                target = float(params["value"])
            elif cmd_id == number.Commands.INCREMENT:
                target = current + step
            elif cmd_id == number.Commands.DECREMENT:
                target = current - step
            else:
                return StatusCodes.NOT_IMPLEMENTED
        except (TypeError, ValueError):
            return StatusCodes.BAD_REQUEST
        target_int = max(0, min(self._maximum, round(target)))
        if self._key == "display_brightness":
            success = await self._device.set_display_brightness(target_int)
        else:
            success = await self._device.set_knob_brightness(target_int)
        return StatusCodes.OK if success else StatusCodes.SERVER_ERROR


def create_numbers(config: EversoloConfig, device: EversoloDevice) -> list:
    entities = [EversoloBrightnessNumber(config, device, "display_brightness", "Display Brightness", 115, 5)]
    if "A10" not in (config.model or ""):
        entities.append(EversoloBrightnessNumber(config, device, "knob_brightness", "Knob Brightness", 255, 5))
    return entities
