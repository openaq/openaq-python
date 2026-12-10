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

CountriesOrderBy: TypeAlias = Literal["id"]
_COUNTRIES_ORDER_BY_VALUES: tuple[CountriesOrderBy, ...] = get_args(CountriesOrderBy)

InstrumentsOrderBy: TypeAlias = Literal["id"]
_INSTRUMENTS_ORDER_BY_VALUES: tuple[InstrumentsOrderBy, ...] = get_args(
    InstrumentsOrderBy
)

LicensesOrderBy: TypeAlias = Literal["id"]
_LICENSES_ORDER_BY_VALUES: tuple[LicensesOrderBy, ...] = get_args(LicensesOrderBy)

LocationsOrderBy: TypeAlias = Literal["id"]
_LOCATIONS_ORDER_BY_VALUES: tuple[LocationsOrderBy, ...] = get_args(LocationsOrderBy)

ManufacturersOrderBy: TypeAlias = Literal["id"]
_MANUFACTURERS_ORDER_BY_VALUES: tuple[ManufacturersOrderBy, ...] = get_args(
    ManufacturersOrderBy
)

OwnersOrderBy: TypeAlias = Literal["id"]
_OWNERS_ORDER_BY_VALUES: tuple[OwnersOrderBy, ...] = get_args(OwnersOrderBy)

ParametersOrderBy: TypeAlias = Literal["id"]
_PARAMETERS_ORDER_BY_VALUES: tuple[ParametersOrderBy, ...] = get_args(ParametersOrderBy)

ParametersLatestOrderBy: TypeAlias = Literal["sensors_id", "locations_id"]
_PARAMETERS_LATEST_ORDER_BY_VALUES: tuple[ParametersLatestOrderBy, ...] = get_args(
    ParametersLatestOrderBy
)

ProvidersOrderBy: TypeAlias = Literal["id"]
_PROVIDERS_ORDER_BY_VALUES: tuple[ProvidersOrderBy, ...] = get_args(ProvidersOrderBy)

CoordinatesRadius: TypeAlias = tuple[tuple[float, float], int, None]

BboxOnly: TypeAlias = tuple[None, None, tuple[float, float, float, float]]


class OpenAQConfig(TypedDict, total=False):
    """Type definition for .openaq.toml configuration file."""

    api_key: str | None
