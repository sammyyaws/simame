import { configureStore } from "@reduxjs/toolkit";
import { useDispatch, useSelector } from "react-redux";

import notices from "./notices";

/** Redux holds app-wide interface state. Data from the API lives in React Query. */
export const makeStore = () => configureStore({ reducer: { notices } });

type Store = ReturnType<typeof makeStore>;
export const useAppDispatch = useDispatch.withTypes<Store["dispatch"]>();
export const useAppSelector = useSelector.withTypes<ReturnType<Store["getState"]>>();
