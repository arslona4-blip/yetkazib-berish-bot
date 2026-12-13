import type { CapacitorConfig } from '@capacitor/cli'
import { existsSync, readFileSync } from 'node:fs'

// Admin panel manzili (Railway). apk.bat birinchi marta so'raydi va shu faylga yozadi.
const urlFile = 'android-assets/url.txt'
const url = existsSync(urlFile)
  ? readFileSync(urlFile, 'utf8').trim()
  : 'https://SIZNING-DOMEN.up.railway.app/admin/'

const config: CapacitorConfig = {
  appId: 'uz.barakamarket.admin',
  appName: 'Baraka Admin',
  webDir: '../admin',
  server: {
    url,
    cleartext: false,
  },
  plugins: {
    PushNotifications: {
      presentationOptions: ['badge', 'sound', 'alert'],
    },
  },
}

export default config
