import { ButtonLink } from "@/components/ui/button";
import { PageHeader } from "@/components/ui/page";
import { routes } from "@/config/routes";
import { text } from "@/content";

export default function NotFound() {
  return (
    <>
      <PageHeader title={text.errors.notFoundTitle} intro={text.errors.notFound} />
      <ButtonLink href={routes.home}>{text.errors.goHome}</ButtonLink>
    </>
  );
}
