import axios from 'axios'

const baseURL = import.meta.env.VITE_API_URL?.replace(/\/$/, '') || ''

export const isDemoMode = !baseURL

const client = axios.create({
  baseURL,
  timeout: 15000,
})

export const demoAppliances = [
  { name: 'Room Heater', watts: 2000, quantity: 1, hours: 4, days: 30 },
  { name: 'Geyser', watts: 2000, quantity: 1, hours: 1, days: 30 },
]

const demoBill = {
  bill_id: 'illustrative-bill',
  units: 420,
  amount: 3500,
  billing_period: 'November 2026',
  previous_reading: 12840,
  current_reading: 13260,
  tariff: 8,
  missing_fields: [],
}

const demoRecommendations = [
  { appliance: 'Room Heater', action: 'Reduce unnecessary usage', estimated_savings: 120 },
  { appliance: 'Geyser', action: 'Use a timer and lower the thermostat slightly', estimated_savings: 85 },
  { appliance: 'Lighting', action: 'Switch off unused rooms and use task lighting', estimated_savings: 45 },
  { appliance: 'Room Heater', action: 'Close doors and curtains to retain warmth', estimated_savings: 60 },
  { appliance: 'Geyser', action: 'Group hot-water use into one heating window', estimated_savings: 35 },
]

const demoWeeklyPlan = [
  { day: 'Monday', task: 'Review heater usage and choose a comfortable daily limit', completed: false },
  { day: 'Tuesday', task: 'Set a geyser timer for your usual morning routine', completed: false },
  { day: 'Wednesday', task: 'Close doors and curtains before heating a room', completed: false },
  { day: 'Thursday', task: 'Turn off lights in rooms nobody is using', completed: false },
  { day: 'Friday', task: 'Check the geyser thermostat and reduce it slightly if comfortable', completed: false },
  { day: 'Saturday', task: 'Compare your appliance routine with the plan', completed: false },
  { day: 'Sunday', task: 'Keep the changes that felt comfortable this week', completed: false },
]

export async function getHealth() {
  if (isDemoMode) return { status: 'demo' }
  const { data } = await client.get('/api/health')
  return data
}

export async function uploadBill(file) {
  if (isDemoMode) return { ...demoBill, bill_id: `illustrative-${file.name}` }
  const formData = new FormData()
  formData.append('file', file)
  const { data } = await client.post('/api/bills/upload', formData)
  return data
}

export async function saveAppliances(appliances) {
  if (isDemoMode) return { saved: true, appliances }
  const { data } = await client.post('/api/appliances', { appliances })
  return data
}

export async function analyze(payload) {
  if (isDemoMode) {
    const estimatedUnits = payload.appliances.reduce((total, appliance) => (
      total + appliance.watts * appliance.hours * (appliance.days || 30) * appliance.quantity / 1000
    ), 0)
    return {
      total_bill_units: payload.bill_units,
      estimated_appliance_units: Number(estimatedUnits.toFixed(1)),
      estimated_appliance_cost: Number((estimatedUnits * Number(payload.tariff ?? 0)).toFixed(2)),
      recommendations: [demoRecommendations[0]],
      weekly_plan: demoWeeklyPlan,
      illustrative: true,
    }
  }
  const { data } = await client.post('/api/analyze', payload)
  return data
}

export async function getRecommendations(payload) {
  if (isDemoMode) return { recommendations: demoRecommendations, weekly_plan: demoWeeklyPlan }
  const { data } = await client.post('/api/recommendations', payload)
  return data
}

export async function simulate(payload) {
  if (isDemoMode) {
    const estimatedUnits = payload.appliances.reduce((total, appliance) => (
      total + appliance.watts * appliance.hours * (appliance.days || 30) * appliance.quantity / 1000
    ), 0)
    return {
      estimated_appliance_units: Number(estimatedUnits.toFixed(1)),
      estimated_appliance_cost: Number((estimatedUnits * (payload.tariff || 8)).toFixed(2)),
      illustrative: true,
    }
  }
  const { data } = await client.post('/api/simulate', payload)
  return data
}

export async function getHistory() {
  if (isDemoMode) return []
  const { data } = await client.get('/api/history')
  return data
}

export async function updateWeeklyTask(taskId, completed) {
  const { data } = await client.patch(`/api/weekly-plans/${taskId}`, { completed })
  return data
}

export function getDemoRecommendations() {
  return { recommendations: demoRecommendations, weekly_plan: demoWeeklyPlan }
}