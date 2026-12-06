"""Shared custom types."""

from typing import Literal, TypeAlias, TypedDict, get_args

Rollup: TypeAlias = Literal[
    "hourly",
    "daily",
    "monthly",
    "yearly",
    "hourofday",
    "dayofweek",
    "monthofyear",
]

_ROLLUP_VALUES = get_args(Rollup)

DatetimeData: TypeAlias = Literal["measurements", "hours"]

DateData: TypeAlias = Literal["days", "years"]

Data: TypeAlias = DatetimeData | DateData
_DATA_VALUES = get_args(DatetimeData) + get_args(DateData)

ParameterType: TypeAlias = Literal["pollutant", "meteorological"]
_PARAMETER_TYPE_VALUES = get_args(ParameterType)

SortOrder: TypeAlias = Literal["asc", "desc", "ASC", "DESC"]
_SORT_ORDER_VALUES = get_args(SortOrder)

LatestOrderBy: TypeAlias = Literal["sensors_id", "locations_id"]
_LATEST_ORDER_BY_VALUES = get_args(LatestOrderBy)

CoordinatesRadius: TypeAlias = tuple[tuple[float, float], int, None]

BboxOnly: TypeAlias = tuple[None, None, tuple[float, float, float, float]]


class OpenAQConfig(TypedDict, total=False):
    """Type definition for .openaq.toml configuration file."""

    api_key: str | None
