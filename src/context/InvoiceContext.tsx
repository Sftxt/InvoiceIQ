import { useEffect, useMemo, useState, type ReactNode } from 'react'
import { mockInvoices } from '../data/mockInvoices'
import type { Invoice } from '../types/invoice'
import { approveApiInvoice, listApiInvoices, updateApiInvoice, uploadApiInvoice } from '../utils/invoiceApi'
import { InvoiceContext, type InvoiceContextValue } from './state'
import { useAuth } from './useAuth'

const STORAGE_KEY = 'invoiceiq.records.v1'

function loadInvoices(): Invoice[] {
  try {
    const stored = localStorage.getItem(STORAGE_KEY)
    if (!stored) return mockInvoices
    const parsed: unknown = JSON.parse(stored)
    return Array.isArray(parsed) ? parsed as Invoice[] : mockInvoices
  } catch {
    return mockInvoices
  }
}

export function InvoiceProvider({ children }: { children: ReactNode }) {
  const { user, loading: authLoading } = useAuth()
  const [invoices, setInvoices] = useState<Invoice[]>(loadInvoices)
  const [apiLoading, setApiLoading] = useState(true)
  const [apiError, setApiError] = useState<string | null>(null)

  useEffect(() => {
    if (authLoading || !user) return

    let active = true

    listApiInvoices()
      .then((apiInvoices) => {
        if (active) setInvoices((current) => {
          const localOnly = current.filter((invoice) => invoice.source === 'upload' && !apiInvoices.some((item) => item.id === invoice.id))
          return [...apiInvoices, ...localOnly]
        })
        setApiError(null)
      })
      .catch((error: unknown) => {
        setApiError(error instanceof Error ? error.message : 'Could not load invoices from the API.')
      })
      .finally(() => {
        if (active) setApiLoading(false)
      })

    return () => { active = false }
  }, [authLoading, user])

  useEffect(() => {
    try {
      const persistentRecords = invoices.map((invoice) => ({ ...invoice, documentData: null }))
      localStorage.setItem(STORAGE_KEY, JSON.stringify(persistentRecords))
    } catch {
      // Keep the current session usable when browser storage is full or unavailable.
    }
  }, [invoices])

  const value = useMemo<InvoiceContextValue>(() => ({
    invoices,
    apiLoading,
    apiError,
    addInvoice: (invoice) => setInvoices((current) => [invoice, ...current]),
    updateInvoice: (id, changes) => setInvoices((current) => current.map((invoice) => (
      invoice.id === id ? { ...invoice, ...changes, updatedAt: new Date().toISOString() } : invoice
    ))),
    uploadInvoice: async (file) => {
      const uploaded = await uploadApiInvoice(file)
      setInvoices((current) => [uploaded, ...current.filter((invoice) => invoice.id !== uploaded.id)])
      return uploaded
    },
    saveApiInvoice: async (id, data, correctedFields) => {
      const updated = await updateApiInvoice(id, data, correctedFields)
      setInvoices((current) => current.map((invoice) => invoice.id === id ? updated : invoice))
      return updated
    },
    approveApiInvoice: async (id, data, correctedFields) => {
      const updated = await approveApiInvoice(id, data, correctedFields)
      setInvoices((current) => current.map((invoice) => invoice.id === id ? updated : invoice))
      return updated
    },
  }), [invoices, apiLoading, apiError])

  return <InvoiceContext.Provider value={value}>{children}</InvoiceContext.Provider>
}

