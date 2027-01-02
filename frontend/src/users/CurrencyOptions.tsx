import { NativeSelectOption } from "@/components/ui/native-select"
import { CURRENCIES, showCurrency } from "@/users/currencies"

/** Every currency to choose from, for inside a NativeSelect. */
export function CurrencyOptions() {
  return CURRENCIES.map((currency) => (
    <NativeSelectOption key={currency} value={currency}>
      {showCurrency(currency)}
    </NativeSelectOption>
  ))
}
