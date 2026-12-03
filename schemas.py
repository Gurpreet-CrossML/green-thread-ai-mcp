from pydantic import BaseModel, Field


class EULabel(BaseModel):
    """
    EULabel model describing EU tyre label information for a tyre.

    Attributes:
        wet_grip (Optional[str]): Wet grip class (e.g. 'A'..'G') or other wet grip descriptor. None if not provided.
        noise_db (Optional[int]): External rolling noise level, typically expressed as an integer (e.g. 72). None if unknown.
        rolling_resistance (Optional[str]): Rolling resistance class or value (e.g. 'A'..'G' or a numeric code). None if not provided.
    """

    wet_grip: str | None = None
    noise_db: int | None = None
    rolling_resistance: str | None = None


class Tyre(BaseModel):
    """
    Tyre model describing a tyre product and its commercial/technical attributes.

    Attributes:
        tyre_id (Optional[str]): Optional unique identifier for the tyre.
        name (Optional[str]): Optional name of the tyre.
        brand (Optional[str]): Manufacturer or brand name.
        model (Optional[str]): Model or variant name of the tyre.
        size (Optional[str]): Tyre size specification (e.g. "205/55 R16").
        load_index (Optional[int]): Numeric load carrying capacity index.
        speed_rating (Optional[str]): Speed rating letter (e.g. "H", "V").
        season (Optional[str]): Season classification (e.g. "summer", "winter", "all-season","studded").
        season_title (Optional[str]): Human-readable season title.
        eu_label (EULabel): EU label object containing efficiency/safety ratings (required).
        features (Optional[list]): List of additional features or attributes (e.g. ["run-flat", "noise-reduced"]).
        description (Optional[str]): Optional description of the tyre.
        price (Optional[float]): Unit price of the tyre.
        currency (Optional[str]): Currency code for the price (e.g. "EUR", "USD").
        availability (bool): Whether the tyre is available for purchase. Defaults to False.
        in_stock (Optional[int]): Quantity currently in stock.
        delivery_time_hrs (Optional[int]): Estimated delivery time in hours.
        buy_link (Optional[str]): URL linking to a purchase page for the tyre.
        image_url (Optional[str]): URL to an image of the tyre.
        is_premium (Optional[bool]): Filter by premium status.

    Notes:
        - This class is intended as a Pydantic BaseModel for validation and serialization.
        - Fields typed as Optional[...] may be None when information is missing.
        - eu_label is expected to be an instance of EULabel representing official EU tyre ratings.
    """

    tyre_id: str | None = None
    name: str | None = None
    brand: str | None = None
    model: str | None = None
    size: str | None = None
    load_index: int | None = None
    speed_rating: str | None = None
    season: str | None = None
    season_title: str | None = None
    eu_label: EULabel | None = None
    features: list | None = None
    description: str | None = None
    price: float | None = None
    currency: str | None = None
    availability: bool = False
    in_stock: int | None = None
    delivery_time_hrs: int | None = None
    buy_link: str | None = None
    image_url: str | None = None
    is_premium: bool | None = False

    def __init__(self, **data):
        """
        Initialize a Tyre instance with provided data.

        Parameters
        ----------
        **data : dict
            Keyword arguments corresponding to Tyre attributes.

        Returns
        -------
        None
        """
        image_url = data.pop("image", data.get("image_url"))
        super().__init__(**{**data, "image_url": image_url})


class Tyres(BaseModel):
    """
    Container model representing a paginated collection of Tyre items.

    Attributes:
        tyres (list[Tyre]): List of Tyre instances contained in the current page. Defaults to an empty list.
        current_page (Optional[int]): The current page number (typically 1-based). Set to None when unknown.
        total_pages (Optional[int]): Total number of pages available. Set to None when unknown.
        total_results (Optional[int]): Total number of matching results across all pages. Set to None when unknown.
        has_next_page (Optional[bool]): True if there is a subsequent page available; False if not; None if unknown.
        has_previous_page (Optional[bool]): True if there is a preceding page available; False if not; None if unknown.

    Usage:
        This docstring describes a Pydantic BaseModel used for serializing/deserializing paginated API responses
        that return tyre records. Fields with a None value indicate that pagination metadata was not provided.
    """

    tyres: list[Tyre] = []
    current_page: int | None = None
    total_pages: int | None = None
    total_results: int | None = None
    has_next_page: bool | None = None
    has_previous_page: bool | None = None

    def __init__(
        self,
        tyres: list[Tyre] = [],
        current_page: int | None = None,
        total_pages: int | None = None,
    ):
        """
        Initialize the pagination schema for a collection of Tyre objects.

        Parameters
        ----------
        tyres : list[Tyre], optional
            List of Tyre objects to include on this page. Defaults to an empty list.
        current_page : Optional[int], optional
            Index of the current page (1-based). If None, pagination state may be partial or unknown.
        total_pages : Optional[int], optional
            Total number of pages available. If None, total/next-page calculation may be limited.

        Behavior
        --------
        This initializer computes and forwards additional pagination metadata to the parent class initializer:
        - total_results is computed by calling self.get_total_results(tyres)
        - has_next_page is computed by calling self.get_has_next_page(current_page, total_pages)
        - has_previous_page is computed by calling self.get_has_previous_page(current_page)

        Returns
        -------
        None

        Raises
        ------
        Any exceptions raised by get_total_results, get_has_next_page, or get_has_previous_page will propagate to the caller.

        Notes
        -----
        Using a mutable default argument for `tyres` (an empty list) is unsafe because the same list instance is shared across calls.
        Prefer using None and creating a fresh list inside the method to avoid unintended shared state.
        """
        super().__init__(
            tyres=tyres,
            current_page=current_page,
            total_pages=total_pages,
            total_results=self.get_total_results(tyres),
            has_next_page=self.get_has_next_page(current_page, total_pages),
            has_previous_page=self.get_has_previous_page(current_page),
        )

    def get_total_results(self, tyres) -> int:
        """
        Return the total number of tyre results.

        Parameters
        ----------
        tyres : Sized
            A collection of tyre items. The object must support len().

        Returns
        -------
        int
            The number of items in the provided tyres collection.

        Raises
        ------
        TypeError
            If the provided tyres object does not support len().
        """
        return len(tyres)

    def get_has_next_page(self, current_page, total_pages) -> bool | None:
        """
        Determine whether there is a next page.

        Parameters
        ----------
        current_page : Optional[int]
            The current page number (parameter is present for signature compatibility;
            the implementation uses self.current_page).
        total_pages : Optional[int]
            The total number of pages (parameter is present for signature compatibility;
            the implementation uses self.total_pages).

        Returns
        -------
        Optional[bool]
            - True if a next page exists (current page is less than total pages).
            - False if no next page exists (current page is greater than or equal to total pages).
            - None if either the current page or total pages value is missing (None).
        """
        if current_page is not None and total_pages is not None:
            return current_page < total_pages
        return None

    def get_has_previous_page(self, current_page) -> bool | None:
        """
        Return whether a previous page exists.

        The method inspects the instance attribute self.current_page. If that attribute
        is set (not None), it returns True when the current page number is greater than 1,
        False when it equals 1 (no previous page). If self.current_page is None, the
        method returns None to indicate the current page is unknown.

        Parameters
        ----------
        current_page
            Present for API compatibility but not used: the method reads self.current_page.

        Returns
        -------
        Optional[bool]
            True if a previous page exists (current page > 1),
            False if on the first page (current page == 1),
            None if the current page is unknown.
        """
        if current_page is not None:
            return current_page > 1
        return None


class VehicleOEMTyres(BaseModel):
    """
    Model representing a collection of tyre options for a specific vehicle OEM.

    Attributes:
        status (str): The status of the response (e.g. "success").
        options (list[str]): A list of tyre size options associated with the OEM (e.g. ["245/35 R20", "225/55 R17"]).
        message (str, optional): An optional message providing additional information (e.g. "Brand not found").
    """

    status: str
    options: list[str] = []
    message: str | None = None


class VehicleOEMTyresResponse(BaseModel):
    """
    Model representing a collection of tyre options and other details for a specific vehicle OEM.

    Args:
    predicted_oem_front_tyre_size (Optional[str]): The predicted OEM front tyre size for the vehicle (e.g. "245/35R20"). None if not available.
    oem_front_tyre_sizes (list[str]): A list of OEM front tyre size options for the vehicle (e.g. ["245/35R20", "225/55R17"]).
    predicted_oem_rear_tyre_size (Optional[str]): The predicted OEM rear tyre size for the vehicle (e.g. "275/30R20"). None if not available.
    oem_rear_tyre_sizes (list[str]): A list of OEM rear tyre size options for the vehicle (e.g. ["275/30R20", "255/40R18"]).
    confidence (Optional[float]): Confidence score for the predicted tyre sizes, on a scale from 0.0 to 1.0. None if not available.
    wheel_diameter_inches (Optional[int]): The estimated wheel diameter in inches (e.g. 20). None if not available.
    rim_type_estimate (Optional[str]): An estimate of the rim type (e.g. "alloy", "steel"). None if not available.
    load_index (Optional[int]): The estimated load index for the tyres (e.g. 95). None if not available.
    speed_rating (Optional[str]): The estimated speed rating for the tyres (e.g. "Y"). None if not available.
    """

    predicted_oem_front_tyre_size: str | None = None
    oem_front_tyre_sizes: list[str] = []
    predicted_oem_rear_tyre_size: str | None = None
    oem_rear_tyre_sizes: list[str] = []
    confidence: float | None = None
    wheel_diameter_inches: int | None = None
    rim_type_estimate: str | None = None
    load_index: int | None = None
    speed_rating: str | None = None


class TyreCombinationResult(BaseModel):
    """Represent a compatible front and rear tyre combination.

    Attributes:
        brand (Optional[str]): Shared brand when both axles use the same brand.
        front_brand (str): Brand selected for the front axle.
        rear_brand (str): Brand selected for the rear axle.
        model (Optional[str]): Legacy shared model field.
        front_model (Optional[str]): Front-axle tyre model.
        rear_model (Optional[str]): Rear-axle tyre model.
        is_premium (bool): Whether all selected tyre options are premium.
        front_tyres (List[Tyre]): Available tyre options for the front axle.
        rear_tyres (List[Tyre]): Available tyre options for the rear axle.

    Functions:
        None.
    """

    brand: str | None = Field(
        default=None,
        description="Shared brand when both axles use the same brand; otherwise None.",
    )
    front_brand: str = Field(description="Brand selected for the front axle.")
    rear_brand: str = Field(description="Brand selected for the rear axle.")
    model: str | None = Field(
        default=None,
        description="Legacy shared model field; use front_model and rear_model.",
    )
    front_model: str | None = Field(
        default=None,
        description="Tyre model fitted to the front axle.",
    )
    rear_model: str | None = Field(
        default=None,
        description="Tyre model fitted to the rear axle.",
    )
    is_premium: bool = Field(
        description="Indicates whether all selected tyre options are premium."
    )
    front_tyres: list[Tyre] = Field(
        default_factory=list,
        description="Available tyre options for the front axle.",
    )
    rear_tyres: list[Tyre] = Field(
        default_factory=list,
        description="Available tyre options for the rear axle.",
    )


class TyreCombinationsResponse(BaseModel):
    """Represent the response containing compatible front and rear tyre combinations.

    Attributes:
        status (str): Response status, either success or error.
        message (str): Human-readable response message.
        data (List[TyreCombinationResult]): Compatible tyre combinations.
    """

    status: str
    message: str
    data: list[TyreCombinationResult] = Field(default_factory=list)
