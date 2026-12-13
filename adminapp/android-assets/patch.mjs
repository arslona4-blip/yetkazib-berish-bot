// AndroidManifest ga bildirishnoma ruxsatini qo'shadi (Android 13+)
import { readFileSync, writeFileSync } from 'node:fs'
const p = 'android/app/src/main/AndroidManifest.xml'
let s = readFileSync(p, 'utf8')
if (!s.includes('POST_NOTIFICATIONS')) {
  s = s.replace(
    '<uses-permission android:name="android.permission.INTERNET" />',
    '<uses-permission android:name="android.permission.INTERNET" />\n    <uses-permission android:name="android.permission.POST_NOTIFICATIONS" />',
  )
  writeFileSync(p, s)
  console.log('POST_NOTIFICATIONS qo\'shildi')
}
