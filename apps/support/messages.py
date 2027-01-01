"""Every text message Simame sends. Keep them short: long messages cost more."""

MESSAGES = {
    # To the customer
    "rider_to_customer": "{app}: a rider is on the way to collect order {code}. {link}",
    "check_count": "{app}: {laundry} counted {count} items on order {code}. You entered {entered}. "
    "Check and pay {amount} so washing can start: {link}",
    "count_reminder": "{app}: order {code} is waiting for you. Washing starts when you check the "
    "count and pay. Without an answer by {answer_by}, your clothes go back unwashed. {link}",
    "count_decided": "{app}: we checked the count on order {code}. {link}",
    "unwashed": "{app}: order {code} will be returned unwashed. {link}",
    "ready_delivery": "{app}: order {code} is ready. We will bring it to you. {link}",
    "ready_collection": "{app}: order {code} is ready at {laundry}. {hours}. "
    "Your collection code is {collection_code}. Directions: {directions}",
    "rider_returning": "{app}: a rider is on the way with order {code}. {link}",
    "finished": "{app}: order {code} is complete. Tell us within {hours_left} hours "
    "if anything is wrong: {link}",
    "laundry_refused": "{app}: {laundry} cannot take order {code}: {reason} "
    "Choose another laundry or get your money back: {link}",
    "cancelled": "{app}: order {code} is cancelled. {reason} {link}",
    "drop_off_reminder": "{app}: {laundry} is expecting order {code} today. {directions}",
    "collect_reminder": "{app}: order {code} is waiting for you at {laundry}. {directions}",
    "new_ready_date": "{app}: {laundry} needs more time for order {code}. "
    "It should be ready on {ready_at}. {link}",
    "trip_failed": "{app}: the rider could not complete the trip for order {code}: {reason} {link}",
    "claim_update": "{app}: there is news about your report on order {code}. {link}",
    # To the laundry
    "new_order": "{app}: new order {code} for {date}. You can refuse it for {minutes} minutes.",
    "order_cancelled_laundry": "{app}: order {code} was cancelled.",
    "order_paid": "{app}: order {code} is paid. You can start washing.",
    "recount": "{app}: the customer does not agree with the count on order {code}. "
    "Please count again and add a new photo.",
    "payment_account": "{app}: your laundry is now paid to {network}, number ending {digits}. "
    "If this was not you, contact us at once.",
    "claim_laundry": "{app}: a customer reported a problem with order {code}. "
    "Answer within {hours_left} hours.",
    # To the rider
    "trip_offer": "{app}: trip for order {code}, you earn {amount}. Open to accept: {trip_link}",
}

# These values are sent but never stored.
SECRET_VALUES = {"collection_code", "trip_link"}
