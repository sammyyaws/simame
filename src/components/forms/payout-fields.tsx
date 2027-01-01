import { text } from "@/content";

import { TextField } from "./fields";

/** Where earnings are sent, for laundries and riders. */
export const PayoutFields = () => (
  <>
    <TextField
      name="payout_network"
      label={text.earnings.network}
      hint={text.earnings.networkHint}
    />
    <TextField name="payout_number" label={text.earnings.number} autoComplete="off" />
    <TextField name="payout_name" label={text.earnings.accountName} />
  </>
);
