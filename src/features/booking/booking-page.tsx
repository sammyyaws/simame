"use client";

import { useParams, useRouter, useSearchParams } from "next/navigation";
import { useState } from "react";

import { AppForm } from "@/components/forms/app-form";
import { CheckboxField, TextField } from "@/components/forms/fields";
import { ActionButton } from "@/components/ui/action-button";
import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { ValueRow } from "@/components/ui/line-row";
import { PageHeader, Section } from "@/components/ui/page";
import { Loading, QueryState } from "@/components/ui/query-state";
import { routes, signInTo } from "@/config/routes";
import { text } from "@/content";
import { useSession } from "@/features/auth/api";
import { useOrder, usePay } from "@/features/orders/api";
import { PlaceCard, TotalRows } from "@/features/orders/order-parts";
import { saveDraft, takeDraft } from "@/lib/draft";
import { fill, formatDate, formatDay } from "@/lib/format";
import { formatMoney } from "@/lib/money";
import type { CustomerOrder, Laundry, Quote, User } from "@/lib/types";

import { useAddresses, useLaundry, usePlaceOrder, useQuote, useSaveAddress } from "./api";
import { BasketFields, HandoverFields, PlaceFields, WhenFields } from "./fields";
import { Rating } from "./search";
import {
  basketTotal,
  bookingSchema,
  neededPlaces,
  startValues,
  toQuoteRequest,
  type BookingValues,
} from "./values";

const copy = text.booking;
const draftKey = (laundry: string) => `booking:${laundry}`;

function QuoteReview({
  quote,
  laundry,
  moving,
  onChange,
}: {
  quote: Quote;
  laundry: Laundry;
  moving: string | null;
  onChange: () => void;
}) {
  const place = usePlaceOrder(moving);
  const pay = usePay();
  const router = useRouter();

  const go = async () => {
    const order = await place.mutateAsync(quote.id);
    if (order.amount_due > 0) await pay.mutateAsync(order.id);
    else router.push(routes.order(order.id));
  };

  return (
    <div className="max-w-xl">
      <PageHeader
        title={copy.review}
        intro={`${laundry.name}, ${formatDay(quote.scheduled_date)}`}
      />
      <dl>
        {quote.lines.map((line) => (
          <ValueRow
            key={`${line.service_name}${line.garment_name}`}
            label={`${line.quantity} × ${line.garment_name}, ${line.service_name}`}
            value={formatMoney(line.quantity * line.unit_amount, quote.currency)}
          />
        ))}
        <div className="mt-2 border-t border-line pt-2">
          <TotalRows totals={quote} isEstimate />
        </div>
      </dl>
      <p className="mt-4 text-ink-muted">{copy.estimateHelp}</p>
      <p className="mt-1 mb-6 font-semibold">
        {fill(copy.hold, { time: formatDate(quote.expires_at, laundry.timezone) })}
      </p>
      <div className="flex flex-wrap gap-3">
        <ActionButton run={go}>
          {moving
            ? copy.move
            : quote.due_now
              ? fill(copy.placeAndPay, { amount: formatMoney(quote.due_now, quote.currency) })
              : copy.place}
        </ActionButton>
        <Button variant="outline" onClick={onChange}>
          {copy.change}
        </Button>
      </div>
    </div>
  );
}

function BookingForm({
  laundry,
  user,
  initial,
  onQuote,
}: {
  laundry: Laundry;
  user: User | null;
  initial: BookingValues;
  onQuote: (quote: Quote, values: BookingValues) => void;
}) {
  const router = useRouter();
  const params = useSearchParams();
  const addresses = useAddresses(Boolean(user)).data ?? [];
  const getQuote = useQuote();
  const saveAddress = useSaveAddress();

  const submit = async (values: BookingValues) => {
    if (!user) {
      saveDraft(draftKey(laundry.id), values);
      router.push(signInTo(`${routes.laundry(laundry.id)}?${params}`));
      return;
    }
    const quote = await getQuote.mutateAsync(toQuoteRequest(laundry, values));
    if (values.label.trim() && neededPlaces(values).first)
      await saveAddress.mutateAsync({ label: values.label.trim(), ...values.place });
    onQuote(quote, { ...values, label: "" });
  };

  return (
    <AppForm<BookingValues>
      initialValues={initial}
      schema={bookingSchema}
      submitLabel={user ? copy.check : copy.signIn}
      className="max-w-2xl"
      onSubmit={submit}
    >
      {(values) => {
        const { first, second } = neededPlaces(values);
        return (
          <>
            <Section title={copy.itemsTitle} intro={copy.itemsHelp}>
              <BasketFields laundry={laundry} />
            </Section>
            <Section title={copy.howTitle}>
              <HandoverFields laundry={laundry} />
            </Section>
            {first && (
              <Section title={copy.addressTitle}>
                <PlaceFields name="place" laundry={laundry} addresses={addresses} />
                {user && (
                  <TextField
                    name="label"
                    label={copy.label}
                    hint={copy.labelHint}
                    className="mt-5"
                    optional
                  />
                )}
                {values.inbound !== "self_service" && values.return_trip !== "self_service" && (
                  <CheckboxField name="is_same_place" label={copy.sameAddress} className="mt-4" />
                )}
              </Section>
            )}
            {second && (
              <Section title={copy.returnAddressTitle}>
                <PlaceFields name="return_place" laundry={laundry} addresses={addresses} />
              </Section>
            )}
            <Section title={copy.whenTitle}>
              {laundry.dates.length ? (
                <WhenFields laundry={laundry} />
              ) : (
                <Alert tone="warning">{copy.noDates}</Alert>
              )}
            </Section>
            <p className="mb-4 text-lg font-semibold">
              {text.money.laundry}: {formatMoney(basketTotal(values, laundry), laundry.currency)}
            </p>
          </>
        );
      }}
    </AppForm>
  );
}

function Booking({
  laundry,
  user,
  earlier,
  moving,
}: {
  laundry: Laundry;
  user: User | null;
  earlier?: CustomerOrder;
  moving: string | null;
}) {
  const [values, setValues] = useState<BookingValues>(
    () =>
      takeDraft<BookingValues>(draftKey(laundry.id)) ??
      startValues(laundry, user?.phone ?? "", earlier),
  );
  const [quote, setQuote] = useState<Quote | null>(null);

  if (quote)
    return (
      <QuoteReview
        quote={quote}
        laundry={laundry}
        moving={moving}
        onChange={() => setQuote(null)}
      />
    );
  return (
    <>
      <PageHeader title={laundry.name} intro={<Rating {...laundry} />} />
      {moving && earlier && (
        <div className="mb-8">
          <Alert>{fill(copy.moving, { code: earlier.code })}</Alert>
        </div>
      )}
      <div className="mb-10">
        <PlaceCard place={laundry} />
      </div>
      <BookingForm
        laundry={laundry}
        user={user}
        initial={values}
        onQuote={(next, used) => {
          setValues(used);
          setQuote(next);
        }}
      />
      {laundry.reviews.length > 0 && (
        <Section title={copy.reviews}>
          <ul className="max-w-prose space-y-4">
            {laundry.reviews.map((review) => (
              <li key={review.created_at}>
                <p className="font-semibold">{fill(text.review.star, { count: review.rating })}</p>
                <p>{review.comment}</p>
              </li>
            ))}
          </ul>
        </Section>
      )}
    </>
  );
}

/** Loads an earlier order first when the address asks to repeat or move one. */
function WithEarlierOrder(props: {
  id: string;
  laundry: Laundry;
  user: User;
  moving: string | null;
}) {
  return (
    <QueryState query={useOrder("customer", props.id)}>
      {(earlier) => <Booking {...props} earlier={earlier} />}
    </QueryState>
  );
}

export function BookingPage() {
  const { id } = useParams<{ id: string }>();
  const params = useSearchParams();
  const session = useSession();
  const moving = params.get("order");
  const earlier = moving ?? params.get("again");
  return (
    <QueryState query={useLaundry(id)}>
      {(laundry) => {
        if (session.isPending) return <Loading />;
        const user = session.data?.user ?? null;
        return earlier && user ? (
          <WithEarlierOrder id={earlier} laundry={laundry} user={user} moving={moving} />
        ) : (
          <Booking laundry={laundry} user={user} moving={null} />
        );
      }}
    </QueryState>
  );
}
