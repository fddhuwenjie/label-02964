import { ref } from 'vue'

const visible = ref(false)
const message = ref('')
const type = ref('success')
let timer = null

export function useToast() {
  const show = (msg, toastType = 'success', duration = 3000) => {
    if (timer) clearTimeout(timer)
    
    message.value = msg
    type.value = toastType
    visible.value = true
    
    timer = setTimeout(() => {
      visible.value = false
    }, duration)
  }
  
  const success = (msg) => show(msg, 'success')
  const warning = (msg) => show(msg, 'warning')
  const error = (msg) => show(msg, 'error')
  
  return {
    visible,
    message,
    type,
    show,
    success,
    warning,
    error
  }
}
