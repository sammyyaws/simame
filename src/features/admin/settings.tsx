"use client";

import { object } from "yup";

import { AppForm } from "@/components/forms/app-form";
import { SelectField, TextField } from "@/components/forms/fields";
import { ActionButton } from "@/components/ui/action-button";
import { Disclosure } from "@/components/ui/disclosure";
import { PageHeader, RowList, Section } from "@/components/ui/page";
import { QueryState } from "@/components/ui/query-state";
import { endpoints } from "@/config/endpoints";
import { text } from "@/content";
import { hasRole, useSession } from "@/features/auth/api";
import { useCountries } from "@/features/locations/api";
import { fill, weekdayName } from "@/lib/format";
import type { CommissionRule, Role } from "@/lib/types";
import { useSaved } from "@/lib/use-saved";
import { percentage, phone, requiredText, wholeNumber } from "@/lib/validation";

import { useAdminPartners } from "./api";
import { useAdminChange, useCommissionRules, useSettings, useTeam } from "./operations-api";

const copy = text.settings;
const SUPER: Role[] = ["super_administrator"];
const limits = Object.keys(copy.fields) as (keyof typeof copy.fields)[];
const MAY_BE_ZERO = ["minimum_payout", "max_recounts"];
const numbers = [...limits, "minimum_payout"];
const weekdays = Array.from({ length: 7 }, (_, day) => ({
  value: String(day),
  label: weekdayName(day),
}));

function Rules() {
  const change = useAdminChange();
  const saved = useSaved();
  return (
    <QueryState query={useSettings()}>
      {(settings) => (
        <AppForm
          initialValues={Object.fromEntries(
            [...numbers, "payout_weekday"].map((name) => [name, String(settings[name])]),
          )}
          schema={object(
            Object.fromEntries(
              numbers.map((name) => [name, wholeNumber(MAY_BE_ZERO.includes(name) ? 0 : 1)]),
            ),
          )}
          submitLabel={text.common.save}
          onSubmit={async (values) => {
            const body = Object.fromEntries(
              Object.entries(values).map(([name, value]) => [name, Number(value)]),
            );
            await change.mutateAsync({ path: endpoints.adminSettings, body, method: "PATCH" });
            saved();
          }}
        >
          <div className="grid items-end gap-5 sm:grid-cols-2">
            {limits.map((name) => (
              <TextField key={name} name={name} label={copy.fields[name]} inputMode="numeric" />
            ))}
            <SelectField name="payout_weekday" label={copy.payoutDay} options={weekdays} />
            <TextField
              name="minimum_payout"
              label={copy.minimumPayout}
              hint={copy.minimumPayoutHint}
              inputMode="numeric"
            />
          </div>
        </AppForm>
      )}
    </QueryState>
  );
}

const scopeOf = (rule: CommissionRule) =>
  rule.partner_name
    ? fill(copy.scopePartner, { name: rule.partner_name })
    : rule.city_name
      ? fill(copy.scopeCity, { name: rule.city_name })
      : copy.everyone;

function RateRow({ rule, canChange }: { rule: CommissionRule; canChange: boolean }) {
  const change = useAdminChange();
  const saved = useSaved();
  const path = `${endpoints.adminCommission}${rule.id}/`;
  const isDefault = !rule.city && !rule.partner;
  return (
    <li className="p-4">
      <p className="flex justify-between gap-4">
        <span className="font-semibold">{scopeOf(rule)}</span>
        <span className="tabular-nums">{Number(rule.rate)}%</span>
      </p>
      {canChange && (
        <Disclosure label={copy.changeRate}>
          <AppForm
            initialValues={{ rate: rule.rate }}
            schema={object({ rate: percentage })}
            submitLabel={text.common.save}
            className="flex flex-wrap items-end gap-3"
            onSubmit={async (body) => {
              await change.mutateAsync({ path, body, method: "PATCH" });
              saved(copy.rateSaved);
            }}
          >
            <TextField name="rate" label={copy.rate} inputMode="decimal" className="w-32" />
          </AppForm>
          {!isDefault && (
            <ActionButton
              variant="plain"
              run={() => change.mutateAsync({ path, method: "DELETE" })}
              done={copy.rateSaved}
            >
              {text.common.remove}
            </ActionButton>
          )}
        </Disclosure>
      )}
    </li>
  );
}

function AddRate({ rules }: { rules: CommissionRule[] }) {
  const change = useAdminChange();
  const saved = useSaved();
  const cities = useCountries().data?.flatMap((country) => country.cities) ?? [];
  const partners = useAdminPartners("approved", 1).data?.results ?? [];
  const options = [
    ...cities.map(({ id, name }) => ({
      value: `city ${id}`,
      label: fill(copy.scopeCity, { name }),
    })),
    ...partners.map(({ id, name }) => ({
      value: `partner ${id}`,
      label: fill(copy.scopePartner, { name }),
    })),
  ].filter(({ value }) =>
    rules.every((rule) => value !== `city ${rule.city}` && value !== `partner ${rule.partner}`),
  );
  return (
    <AppForm
      key={rules.length}
      initialValues={{ scope: "", rate: "" }}
      schema={object({ scope: requiredText, rate: percentage })}
      submitLabel={copy.addRate}
      onSubmit={async ({ scope, rate }) => {
        const [kind, id] = scope.split(" ");
        await change.mutateAsync({ path: endpoints.adminCommission, body: { [kind]: id, rate } });
        saved(copy.rateSaved);
      }}
    >
      <div className="grid gap-4 sm:grid-cols-[1fr_8rem]">
        <SelectField name="scope" label={copy.scope} options={options} />
        <TextField name="rate" label={copy.rate} inputMode="decimal" />
      </div>
    </AppForm>
  );
}

function Commission({ canChange }: { canChange: boolean }) {
  return (
    <QueryState query={useCommissionRules()}>
      {(rules) => (
        <div className="space-y-6">
          <RowList>
            {rules.map((rule) => (
              <RateRow key={rule.id} rule={rule} canChange={canChange} />
            ))}
          </RowList>
          {canChange ? (
            <AddRate rules={rules} />
          ) : (
            <p className="text-ink-muted">{copy.onlySuper}</p>
          )}
        </div>
      )}
    </QueryState>
  );
}

function Team() {
  const change = useAdminChange();
  const set = (number: string, is_administrator: boolean) =>
    change.mutateAsync({
      path: endpoints.adminTeam,
      body: { phone: number, is_administrator },
    });
  const saved = useSaved();
  return (
    <QueryState query={useTeam()}>
      {(team) => (
        <div className="space-y-6">
          <RowList>
            {team.map((user) => (
              <li key={user.id} className="flex items-center justify-between gap-4 px-4 py-2">
                <span>
                  {user.full_name || user.phone}
                  {user.full_name && <span className="block text-ink-muted">{user.phone}</span>}
                </span>
                {hasRole(user, SUPER) ? (
                  <span className="text-ink-muted">{copy.superAdmin}</span>
                ) : (
                  <ActionButton
                    variant="plain"
                    run={() => set(user.phone, false)}
                    done={copy.teamChanged}
                  >
                    {text.common.remove}
                  </ActionButton>
                )}
              </li>
            ))}
          </RowList>
          <AppForm
            key={team.length}
            initialValues={{ phone: "" }}
            schema={object({ phone })}
            submitLabel={copy.addAdmin}
            onSubmit={async (values) => {
              await set(values.phone, true);
              saved(copy.teamChanged);
            }}
          >
            <TextField name="phone" label={copy.adminPhone} type="tel" autoComplete="off" />
          </AppForm>
        </div>
      )}
    </QueryState>
  );
}

export function AdminSettings() {
  const isSuper = hasRole(useSession().data?.user, SUPER);
  return (
    <div className="max-w-2xl">
      <PageHeader title={copy.title} />
      <Section title={copy.rules}>
        <Rules />
      </Section>
      <Section title={copy.commission} intro={copy.commissionHelp}>
        <Commission canChange={isSuper} />
      </Section>
      {isSuper && (
        <Section title={copy.team}>
          <Team />
        </Section>
      )}
    </div>
  );
}
