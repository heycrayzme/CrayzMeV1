export function formatCurrencyRange(
  minMinor: number | null,
  maxMinor: number | null,
  currency: string,
): string {
  if (minMinor === null && maxMinor === null) {
    return "Cost pending verification";
  }

  const formatAmount = (minor: number) => {
    const major = Math.round(minor / 100);
    if (currency === "INR") {
      return `₹${major.toLocaleString("en-IN")}`;
    }
    return `${currency} ${major.toLocaleString("en-US")}`;
  };

  if (minMinor === 0 && (maxMinor === null || maxMinor === 0)) {
    return "Free / No entry fee";
  }
  if (minMinor !== null && maxMinor !== null && minMinor !== maxMinor) {
    return `${formatAmount(minMinor)} – ${formatAmount(maxMinor)}`;
  }
  const single = minMinor ?? maxMinor ?? 0;
  return formatAmount(single);
}

export function formatDurationMinutes(minutes: number | null): string {
  if (minutes === null || minutes <= 0) {
    return "Duration pending";
  }
  if (minutes < 60) {
    return `${minutes} min`;
  }
  const hours = Math.floor(minutes / 60);
  const rem = minutes % 60;
  return rem === 0 ? `${hours} hr` : `${hours} hr ${rem} min`;
}
