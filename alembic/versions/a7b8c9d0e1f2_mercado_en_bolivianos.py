"""mercado_en_bolivianos

Revision ID: a7b8c9d0e1f2
Revises: f6a7b8c9d0e1
Create Date: 2026-12-08

Los montos del mercado pasan de US$ a Bs. Se usa la misma tasa con la que se
habían convertido a dólares (11.84) y, si el resultado queda a menos de
0.15 de un entero, se redondea (así vuelven los precios redondos originales).
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = 'a7b8c9d0e1f2'
down_revision: Union[str, Sequence[str], None] = 'f6a7b8c9d0e1'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TASA = 11.84


def _a_bs(col: str) -> str:
    v = f"({col} * :r)"
    return f"CASE WHEN ABS({v} - ROUND({v})) < 0.15 THEN ROUND({v}) ELSE ROUND({v}, 2) END"


def upgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text(f"""
        UPDATE listings SET
            price = {_a_bs('price')},
            sale_price_actual = {_a_bs('sale_price_actual')},
            cost = {_a_bs('cost')},
            currency = 'BOB', cost_currency = 'BOB'
        WHERE currency = 'USD'"""), {"r": TASA})
    op.alter_column("listings", "currency", server_default='BOB')
    op.alter_column("listings", "cost_currency", server_default='BOB')


def downgrade() -> None:
    conn = op.get_bind()
    conn.execute(sa.text("""
        UPDATE listings SET
            price = ROUND(price / :r, 2),
            sale_price_actual = ROUND(sale_price_actual / :r, 2),
            cost = ROUND(cost / :r, 2),
            currency = 'USD', cost_currency = 'USD'
        WHERE currency = 'BOB'"""), {"r": TASA})
    op.alter_column("listings", "currency", server_default='USD')
    op.alter_column("listings", "cost_currency", server_default='USD')
