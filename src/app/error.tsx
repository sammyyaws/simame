"use client";

import { Alert } from "@/components/ui/alert";
import { Button } from "@/components/ui/button";
import { text } from "@/content";

export default function ErrorPage() {
  return (
    <div className="space-y-4">
      <Alert tone="danger">{text.errors.unexpected}</Alert>
      <Button onClick={() => window.location.reload()}>{text.common.retry}</Button>
    </div>
  );
}
