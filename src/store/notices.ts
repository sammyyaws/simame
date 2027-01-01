import { createSlice, nanoid, type PayloadAction } from "@reduxjs/toolkit";

export type Notice = { id: string; message: string; tone: "success" | "danger" };

const notices = createSlice({
  name: "notices",
  initialState: [] as Notice[],
  reducers: {
    notify: {
      prepare: (message: string, tone: Notice["tone"] = "success") => ({
        payload: { id: nanoid(), message, tone },
      }),
      reducer: (state, { payload }: PayloadAction<Notice>) => {
        state.push(payload);
      },
    },
    dismiss: (state, { payload }: PayloadAction<string>) =>
      state.filter((notice) => notice.id !== payload),
  },
});

export const { notify, dismiss } = notices.actions;
export default notices.reducer;
