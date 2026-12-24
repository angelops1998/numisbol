"""El «Editado» de los artículos del blog era la fecha de la última visita

Contar cada visita actualizaba updated_at, así que todos figuraban como editados hoy.
La fecha real no se puede recuperar: se borra y vuelve a aparecer con la próxima edición.

Revision ID: b8c9d0e1f2a3
Revises: a7b8c9d0e1f2
"""
from alembic import op

revision = "b8c9d0e1f2a3"
down_revision = "a7b8c9d0e1f2"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute("UPDATE blog_posts SET updated_at = NULL")


def downgrade() -> None:
    pass
