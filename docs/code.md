# Working on the code

## Folders

| Folder | Holds |
|---|---|
| `src/app` | Addresses and layouts only |
| `src/features` | One folder for each area: its screens, and `api.ts` for its data |
| `src/components` | Shared pieces that know nothing about orders or laundries |
| `src/lib` | Helpers: API, money, dates, validation, types |
| `src/config` | Addresses, API paths and settings |
| `src/content` | All text |

## Loading data

React Query holds everything from the API. Show it with `QueryState`, which takes care of loading and errors:

```tsx
<QueryState query={useOrder("customer", id)}>{(order) => <h1>{order.code}</h1>}</QueryState>
```

Redux only holds the short messages at the bottom of the screen.

## Changing data

Every action on an order answers with the whole order, which replaces the one on screen:

```tsx
const act = useOrderAction("partner", order.id);

<ActionButton run={() => act.mutateAsync({ action: "start" })} done={copy.started}>
  {copy.start}
</ActionButton>;
```

## Forms

`AppForm` checks the values, sends them, and puts the API's messages next to the right fields:

```tsx
<AppForm
  initialValues={{ name: "" }}
  schema={object({ name: requiredText })}
  submitLabel={text.common.save}
  onSubmit={(values) => save.mutateAsync(values)}
>
  <TextField name="name" label={copy.name} />
</AppForm>
```

The checks in `src/lib/validation.ts` are there to help people early. The API checks everything again.

## Money and dates

- Money arrives in the smallest unit. Show it with `formatMoney(amount, currency)` and read it from a field with `fromInput`. Never divide by 100: some currencies have no decimals.
- Show times with `formatDate(iso, timezone)`, using the city's time zone when there is one.

## Who may see what

`RequireUser` sends visitors to sign in and hides the admin area. It is only for guidance. The API decides what each person may see or change.

## Settings

| Name | Meaning |
|---|---|
| `API_URL` | Where the API runs. Read when building, so build again after changing it |
| `NEXT_PUBLIC_LOCALE` | How numbers and dates are written |
| `NEXT_PUBLIC_MAP_LINK` | Link that opens a place in a map |
| `NEXT_PUBLIC_MAP_TILES`, `NEXT_PUBLIC_MAP_ATTRIBUTION` | Background map and its credit |
