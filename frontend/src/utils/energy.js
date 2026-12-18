export function estimateApplianceKwh(appliance) {
  return appliance.watts * appliance.hours * (appliance.days || 30) * appliance.quantity / 1000
}

export function formatUnits(value) {
  return new Intl.NumberFormat('en-IN', { maximumFractionDigits: 1 }).format(value)
}

export function formatRupees(value) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(value)
}