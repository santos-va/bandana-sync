// Platform-independent state model. No device permissions or transport side effects.
import defaults from "./initial-state.json" with { type: "json" };
export const initialState = Object.freeze(defaults);
export function transition(state,event,now=Date.now()){
  switch(event.type){
    case "RESET": return {...initialState};
    case "INVITE":
      if(state.phase!=="IDLE" || !Number.isFinite(event.expiresAt) || event.expiresAt<=now) break;
      return {phase:"PAIRING",expiresAt:event.expiresAt,peer:null};
    case "EXPIRE":
      if((state.phase==="PAIRING" || state.phase==="AUTHORIZATION") && now>=state.expiresAt) return {...initialState};
      break;
    case "REQUEST":
      if(state.phase==="PAIRING" && now<state.expiresAt && typeof event.peer==="string" && event.peer)
        return {...state,phase:"AUTHORIZATION",peer:event.peer};
      break;
    case "APPROVE":
      if(state.phase==="AUTHORIZATION" && now<state.expiresAt) return {...state,phase:"CONNECTING"};
      break;
    case "TRANSPORT_READY":
      if(state.phase==="CONNECTING") return {...state,phase:"CONNECTED",expiresAt:null};
      break;
    case "REJECT": case "DISCONNECT": return {...initialState};
  }
  return state;
}
