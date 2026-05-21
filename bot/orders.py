"""Order placement logic — sits between the CLI and the raw API client."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .client import BinanceClient, BinanceAPIError
from .logging_config import setup_logger
from .validators import validate_order_params, ValidationError

logger = setup_logger("trading_bot.orders")


@dataclass
class OrderResult:
    success: bool
    order_id: int | None = None
    client_order_id: str | None = None
    symbol: str | None = None
    side: str | None = None
    order_type: str | None = None
    status: str | None = None
    executed_qty: float | None = None
    avg_price: float | None = None
    raw: dict = field(default_factory=dict)
    error: str | None = None

    def summary(self) -> str:
        if not self.success:
            return f"[FAILED] {self.error}"
        lines = [
            "--- Order Response ---",
            f"  Order ID      : {self.order_id}",
            f"  Client OID    : {self.client_order_id}",
            f"  Symbol        : {self.symbol}",
            f"  Side          : {self.side}",
            f"  Type          : {self.order_type}",
            f"  Status        : {self.status}",
            f"  Executed Qty  : {self.executed_qty}",
            f"  Avg Price     : {self.avg_price if self.avg_price else 'N/A'}",
            "----------------------",
        ]
        return "\n".join(lines)


def _parse_response(raw: dict) -> OrderResult:
    """Convert a raw Binance order response to an OrderResult."""
    avg = raw.get("avgPrice")
    return OrderResult(
        success=True,
        order_id=raw.get("orderId"),
        client_order_id=raw.get("clientOrderId"),
        symbol=raw.get("symbol"),
        side=raw.get("side"),
        order_type=raw.get("type"),
        status=raw.get("status"),
        executed_qty=float(raw.get("executedQty", 0)),
        avg_price=float(avg) if avg and float(avg) > 0 else None,
        raw=raw,
    )


class OrderManager:
    """High-level order operations with built-in validation and logging."""

    def __init__(self, client: BinanceClient):
        self._client = client

    def place(
        self,
        symbol: str,
        side: str,
        order_type: str,
        quantity: str | float,
        price: str | float | None = None,
        stop_price: str | float | None = None,
        time_in_force: str = "GTC",
        reduce_only: bool = False,
    ) -> OrderResult:
        # 1. Validate inputs
        try:
            params = validate_order_params(symbol, side, order_type, quantity, price, stop_price)
        except ValidationError as exc:
            logger.warning("Validation failed: %s", exc)
            return OrderResult(success=False, error=str(exc))

        # 2. Log the request summary
        logger.info(
            "Order request | symbol=%s side=%s type=%s qty=%s price=%s",
            params["symbol"],
            params["side"],
            params["order_type"],
            params["quantity"],
            params.get("price") or params.get("stop_price") or "N/A",
        )

        # 3. Call the API
        try:
            raw = self._client.place_order(
                symbol=params["symbol"],
                side=params["side"],
                order_type=params["order_type"],
                quantity=params["quantity"],
                price=params.get("price"),
                stop_price=params.get("stop_price"),
                time_in_force=time_in_force,
                reduce_only=reduce_only,
            )
        except BinanceAPIError as exc:
            logger.error("API error placing order: %s", exc)
            return OrderResult(success=False, error=str(exc))
        except Exception as exc:
            logger.error("Unexpected error placing order: %s", exc)
            return OrderResult(success=False, error=f"Unexpected error: {exc}")

        result = _parse_response(raw)
        logger.info("Order placed successfully | orderId=%s status=%s", result.order_id, result.status)
        return result
