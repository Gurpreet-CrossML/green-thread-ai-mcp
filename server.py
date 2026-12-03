import re
from typing import Literal

import requests

from mcp.server.fastmcp import FastMCP, Context
from mcp.server.transport_security import TransportSecuritySettings

from schemas import (
    Tyre,
    TyreCombinationResult,
    TyreCombinationsResponse,
    Tyres,
)
from utils import resolve_store, get_url, get_basic_auth, get_headers
from loggings import logger

mcp = FastMCP(
    name=str("Tyre Database Service A service to manage and retrieve tyre data. 1.0.0"),
    transport_security=TransportSecuritySettings(
        enable_dns_rebinding_protection=True,
        allowed_hosts=[
            "127.0.0.1",
            "127.0.0.1:*",
            "localhost",
            "localhost:*",
            "ec2-44-197-115-243.compute-1.amazonaws.com",
            "ec2-44-197-115-243.compute-1.amazonaws.com:*",
            "ec2-13-49-41-40.eu-north-1.compute.amazonaws.com",
            "ec2-13-49-41-40.eu-north-1.compute.amazonaws.com:*",
            "chatbot.renkaat247.fi",
            "chatbot.renkaat247.fi:*",
        ],
        allowed_origins=[
            "http://ec2-44-197-115-243.compute-1.amazonaws.com",
            "https://ec2-44-197-115-243.compute-1.amazonaws.com",
            "http://ec2-13-49-41-40.eu-north-1.compute.amazonaws.com",
            "https://ec2-13-49-41-40.eu-north-1.compute.amazonaws.com",
            "http://localhost",
            "http://localhost:*",
            "http://chatbot.renkaat247.fi",
            "https://chatbot.renkaat247.fi",
        ],
    ),
)


@mcp.tool()
def list_tyres(
    tyre_id: str | None = None,
    brand: str | None = None,
    tyre_size: str | None = None,
    load_index: int | None = None,
    speed_rating: str | None = None,
    season: list[Literal["summer", "lamel", "all_season", "studded"]] | None = None,
    wet_grip: str | None = None,
    noise_db: int | None = None,
    rolling_resistance: str | None = None,
    price_from: float | None = None,
    price_to: float | None = None,
    is_premium: bool | None = None,
    vehicle_type: list[Literal["car", "suv", "van", "moto", "truck", "otr"]]
    | None = None,
    limit: int = 5,
    ctx: Context | None = None,
) -> Tyres:
    """
    List individual tyres matching the requested filters.

    Use this tool when the customer is looking for tyres with a single tyre
    size, or when searching/filtering individual tyres by attributes such as
    brand, season, price, load index, or speed rating.

    Do not use this tool to retrieve axle-specific tyre combinations where
    front and rear tyre sizes differ. Use list_tyre_combinations for that.

    The store is NOT a parameter: its catalogue URL and login are resolved from
    the request headers (see utils.resolve_store), so they never appear in
    this tool's schema and the model cannot choose or influence which store's
    catalogue is queried.

    Args:
        tyre_id (Optional[str]): Filter by tyre ID.
        brand (Optional[str]): Filter by brand.
        tyre_size (Optional[str]): Filter by tyre size.
        load_index (Optional[int]): Filter by load index.
        speed_rating (Optional[str]): Filter by speed rating.
        season (Optional[List[Literal['summer', 'lamel', 'all_season', 'studded']]]): Filter by season.
        wet_grip (Optional[str]): Filter by wet grip class.
        noise_db (Optional[int]): Filter by noise level in dB.
        rolling_resistance (Optional[str]): Filter by rolling resistance class.
        price_from (Optional[float]): Filter by minimum price.
        price_to (Optional[float]): Filter by maximum price.
        is_premium (Optional[bool]): Filter by premium status.
        vehicle_type (Optional[List[Literal['car', 'suv', 'van', 'moto', 'truck', 'otr']]]): Filter by vehicle type.
        limit (int): Maximum number of tyres to return.
        ctx (Context): Injected by FastMCP. Not part of the model-facing schema.

    Returns:
        Tyres: A paginated collection of Tyre items.
    """
    store = resolve_store(ctx)
    url = get_url(store, "tyres")
    response = requests.get(
        url,
        auth=get_basic_auth(store),
        headers=get_headers(),
        params={
            **({"tyre_id": tyre_id} if tyre_id is not None else {}),
            **({"brand": brand} if brand is not None else {}),
            **({"tyre_size": tyre_size} if tyre_size is not None else {}),
            **({"load_index": load_index} if load_index is not None else {}),
            **({"speed_rating": speed_rating} if speed_rating is not None else {}),
            **(
                {"season": ",".join(season)}
                if season is not None and len(season) > 0
                else {}
            ),
            **({"wet_grip": wet_grip} if wet_grip is not None else {}),
            **({"noise_db": noise_db} if noise_db is not None else {}),
            **(
                {"rolling_resistance": rolling_resistance}
                if rolling_resistance is not None
                else {}
            ),
            **({"price_from": price_from} if price_from is not None else {}),
            **({"price_to": price_to} if price_to is not None else {}),
            **({"is_premium": is_premium} if is_premium is not None else {}),
            **(
                {"vehicle_type": ",".join(vehicle_type)}
                if vehicle_type is not None and len(vehicle_type) > 0
                else {}
            ),
        },
    )

    if response.status_code == 200:
        result = response.json()

        # Extract the tyres data and pagination information.
        data = result.get("data", [])
        current_page = result.get("current_page", None)
        total_pages = result.get("total_pages", None)

        # Form the Tyres object and return it.
        return Tyres(
            **{
                # Limit the number of tyres returned
                "tyres": [Tyre(**item) for item in data[:limit]],
                "current_page": current_page,
                "total_pages": total_pages,
            }
        )
    else:
        logger.error(
            f"[{store['code']}] Failed to fetch tyres: "
            f"{response.status_code} - {response.text}"
        )
        return Tyres(tyres=[], current_page=None, total_pages=None)


@mcp.tool()
def list_tyre_combinations(
    front_tyre_size: str,
    rear_tyre_size: str,
    ctx: Context | None = None,
) -> TyreCombinationsResponse:
    """
    Retrieve compatible tyre combinations for different front and rear sizes.

    Front and rear tyres can have different brands and different models.
    Each returned combination contains available tyre options for both axles,
    with compatible seasons.

    Only tyres matching the exact requested axle sizes, availability, and
    stock requirements are included.

    Args:
        front_tyre_size (str): Tyre size required for the front axle.
        rear_tyre_size (str): Tyre size required for the rear axle.
        ctx (Optional[Context]): Injected FastMCP request context.

    Returns:
        TyreCombinationsResponse: Compatible front and rear tyre combinations,
            including separate brands, models, and tyre options.

    Raises:
        No exceptions are propagated; API and parsing failures return an
            error response.
    """
    store_code = "unknown"

    try:
        store = resolve_store(ctx)
        store_code = store["code"]
        url = get_url(store, "tyres")

        axle_tyres = {}

        for axle, tyre_size in (
            ("front", front_tyre_size),
            ("rear", rear_tyre_size),
        ):
            tyres = []
            page = 1
            total_pages = 1

            while page <= total_pages:
                response = requests.get(
                    url,
                    auth=get_basic_auth(store),
                    headers=get_headers(),
                    params={
                        "tyre_size": tyre_size,
                        "page": page,
                    },
                    timeout=30,
                )
                response.raise_for_status()

                result = response.json()

                if result.get("status") != "success":
                    raise ValueError(
                        result.get("message", f"Failed to fetch {axle} tyres.")
                    )

                tyres.extend(Tyre(**item) for item in result.get("data", []))

                total_pages = int(result.get("total_pages") or 1)
                page += 1

            axle_tyres[axle] = tyres

        def normalize_tyre_size(size: str | None) -> str:
            """Normalize tyre sizes for consistent comparison."""
            return re.sub(r"\s+", "", size or "").upper()

        def group_by_brand_and_model(tyres, expected_size):
            """Group available tyres by brand and model for the requested axle.

            Args:
                tyres (List[Tyre]): Tyres retrieved from the catalogue.
                expected_size (str): Required tyre size for this axle.

            Returns:
                dict: Tyres grouped by normalized brand and model.
            """
            groups = {}
            normalized_expected_size = normalize_tyre_size(expected_size)

            for tyre in tyres:
                brand = (tyre.brand or "").strip()
                model = (tyre.model or "").strip()

                if (
                    not brand
                    or not model
                    or normalize_tyre_size(tyre.size) != normalized_expected_size
                    or not tyre.availability
                    or (tyre.in_stock is not None and tyre.in_stock <= 0)
                    or not tyre.season
                ):
                    continue

                brand_key = brand.casefold()
                model_key = model.casefold()

                if brand_key not in groups:
                    groups[brand_key] = {
                        "brand": brand,
                        "models": {},
                    }

                if model_key not in groups[brand_key]["models"]:
                    groups[brand_key]["models"][model_key] = {
                        "model": model,
                        "tyres": [],
                    }

                groups[brand_key]["models"][model_key]["tyres"].append(tyre)

            return groups

        front_groups = group_by_brand_and_model(
            axle_tyres["front"],
            front_tyre_size,
        )
        rear_groups = group_by_brand_and_model(
            axle_tyres["rear"],
            rear_tyre_size,
        )

        combinations = []

        for front_brand in front_groups.values():
            for rear_brand in rear_groups.values():
                for front_model in front_brand["models"].values():
                    for rear_model in rear_brand["models"].values():
                        front_seasons = {
                            tyre.season.casefold()
                            for tyre in front_model["tyres"]
                            if tyre.season
                        }
                        rear_seasons = {
                            tyre.season.casefold()
                            for tyre in rear_model["tyres"]
                            if tyre.season
                        }

                        compatible_seasons = front_seasons.intersection(rear_seasons)

                        if not compatible_seasons:
                            continue

                        front_options = [
                            tyre
                            for tyre in front_model["tyres"]
                            if tyre.season
                            and tyre.season.casefold() in compatible_seasons
                        ]
                        rear_options = [
                            tyre
                            for tyre in rear_model["tyres"]
                            if tyre.season
                            and tyre.season.casefold() in compatible_seasons
                        ]

                        combinations.append(
                            TyreCombinationResult(
                                brand=(
                                    front_brand["brand"]
                                    if front_brand["brand"].casefold()
                                    == rear_brand["brand"].casefold()
                                    else None
                                ),
                                front_brand=front_brand["brand"],
                                rear_brand=rear_brand["brand"],
                                front_model=front_model["model"],
                                rear_model=rear_model["model"],
                                model=(
                                    front_model["model"]
                                    if front_model["model"].casefold()
                                    == rear_model["model"].casefold()
                                    else None
                                ),
                                is_premium=all(
                                    tyre.is_premium is True
                                    for tyre in front_options + rear_options
                                ),
                                front_tyres=front_options,
                                rear_tyres=rear_options,
                            )
                        )

        return TyreCombinationsResponse(
            status="success",
            message=(
                "Tyre combinations fetched successfully."
                if combinations
                else "No compatible tyre combinations found for the requested axle sizes."
            ),
            data=combinations,
        )

    except (requests.RequestException, ValueError) as error:
        logger.error(f"[{store_code}] Failed to build tyre combinations: {error}")
        return TyreCombinationsResponse(
            status="error",
            message="Unable to retrieve valid tyre combinations.",
            data=[],
        )

    except Exception as error:
        logger.exception(
            f"[{store_code}] Unexpected error building tyre combinations: {error}"
        )
        return TyreCombinationsResponse(
            status="error",
            message="Unexpected error retrieving tyre combinations.",
            data=[],
        )


def get_tyre_by_id(store: dict, tyre_id: str) -> Tyre | None:
    """
    Retrieve a tyre by its unique identifier.

    Args:
        store (dict): A store record returned by `utils.resolve_store`.
        tyre_id (str): The unique identifier of the tyre.

    Returns:
        Optional[Tyre]: The Tyre object if found, otherwise None.
    """
    url = get_url(store, f"tyres/{tyre_id}")
    response = requests.get(url, auth=get_basic_auth(store), headers=get_headers())

    if response.status_code == 200:
        result = response.json()
        data = result.get("data", {})
        return Tyre(**data)
    else:
        logger.error(
            f"[{store['code']}] Failed to fetch tyre with ID {tyre_id}: "
            f"{response.status_code} - {response.text}"
        )
        return None


if __name__ == "__main__":
    # mcp.settings.port = 8001
    mcp.run(transport="streamable-http")
