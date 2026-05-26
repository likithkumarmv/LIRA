-- Migration to add whatsapp_sent column to broadcasts table
ALTER TABLE broadcasts ADD COLUMN IF NOT EXISTS whatsapp_sent BOOLEAN DEFAULT false;
