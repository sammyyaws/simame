import { ButtonLink } from "@/components/ui/button";
import { routes } from "@/config/routes";
import { text } from "@/content";
import { CityStatus } from "@/features/home/city-status";
import { WashingLine } from "@/features/home/washing-line";

const copy = text.home;

export default function HomePage() {
  return (
    <div className="space-y-20 pt-4 sm:space-y-28 sm:pt-10">
      <div>
        <h1 className="max-w-[14ch] text-5xl leading-[0.98] font-bold sm:text-7xl">{copy.title}</h1>
        <p className="mt-6 max-w-[52ch] text-lg">{copy.intro}</p>
        <div className="mt-8 flex flex-wrap gap-3">
          <ButtonLink href={routes.partner}>{copy.registerLaundry}</ButtonLink>
          <ButtonLink href="#how" variant="outline">
            {copy.seeHow}
          </ButtonLink>
        </div>
        <CityStatus />
      </div>

      <WashingLine />

      <section id="how" className="scroll-mt-8">
        <h2 className="text-3xl sm:text-4xl">{copy.howTitle}</h2>
        <dl className="mt-8 grid gap-x-12 gap-y-8 md:grid-cols-3">
          {copy.how.map(({ title, body }) => (
            <div key={title}>
              <dt className="font-display text-xl font-semibold">{title}</dt>
              <dd className="mt-2 max-w-prose text-ink-muted">{body}</dd>
            </div>
          ))}
        </dl>
      </section>

      <section className="grid gap-8 rounded-2xl bg-peg p-6 text-on-peg sm:p-12 md:grid-cols-2">
        <div>
          <h2 className="text-3xl sm:text-4xl">{copy.laundryTitle}</h2>
          <p className="mt-3 max-w-prose text-lg">{copy.laundryBody}</p>
        </div>
        <div>
          <ol className="list-decimal space-y-2 pl-6 text-lg marker:font-display marker:font-bold">
            {copy.laundrySteps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
          <ButtonLink href={routes.partner} variant="peg" className="mt-6 border-2 border-on-peg">
            {copy.registerLaundry}
          </ButtonLink>
        </div>
      </section>

      <footer className="text-ink-muted">{copy.footer}</footer>
    </div>
  );
}
