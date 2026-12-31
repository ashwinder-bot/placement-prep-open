from sqlalchemy import ForeignKey
from sqlalchemy.orm import mapped_column


def fk(target: str, *, ondelete: str = "CASCADE", **kwargs):
    return mapped_column(ForeignKey(target, ondelete=ondelete), **kwargs)
