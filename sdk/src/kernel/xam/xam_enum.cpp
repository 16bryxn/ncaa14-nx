/**
 ******************************************************************************
 * Xenia : Xbox 360 Emulator Research Project                                 *
 ******************************************************************************
 * Copyright 2022 Ben Vanik. All rights reserved.                             *
 * Released under the BSD license - see LICENSE in the root for more details. *
 ******************************************************************************
 *
 * @modified    Tom Clay, 2026 - Adapted for ReXGlue runtime
 */

#include <rex/kernel/xam/module.h>
#include <rex/kernel/xam/private.h>
#include <rex/logging.h>
#include <rex/hook.h>
#include <rex/types.h>
#include <rex/string.h>
#include <rex/system/kernel_state.h>
#include <rex/system/xenumerator.h>
#include <rex/system/xtypes.h>

#if REX_PLATFORM_WIN32
#include <rex/platform.h>
#endif

#include <fmt/format.h>

#include <cstring>  // ncaa14-nx: XamCreateEnumeratorHandle

namespace rex {
namespace kernel {
namespace xam {
using namespace rex::system;
using namespace rex::system::xam;

// https://github.com/LestaD/SourceEngine2007/blob/master/se2007/engine/xboxsystem.cpp#L518
uint32_t xeXamEnumerate(uint32_t handle, uint32_t flags, mapped_void buffer_ptr,
                        uint32_t buffer_size, uint32_t* items_returned, uint32_t overlapped_ptr) {
  assert_true(flags == 0);

  auto e = REX_KERNEL_OBJECTS()->LookupObject<XEnumerator>(handle);
  if (!e) {
    return X_ERROR_INVALID_HANDLE;
  }

  auto run = [e, buffer_ptr](uint32_t& extended_error, uint32_t& length) -> X_RESULT {
    X_RESULT result;
    uint32_t item_count = 0;
    if (!buffer_ptr) {
      result = X_ERROR_INVALID_PARAMETER;
    } else {
      result = e->WriteItems(buffer_ptr.guest_address(), buffer_ptr.as<uint8_t*>(), &item_count);
    }
    extended_error = X_HRESULT_FROM_WIN32(result);
    length = item_count;
    return result;
  };

  if (items_returned) {
    assert_true(!overlapped_ptr);
    uint32_t extended_error;
    uint32_t item_count;
    X_RESULT result = run(extended_error, item_count);
    *items_returned = result == X_ERROR_SUCCESS ? item_count : 0;
    return result;
  } else if (overlapped_ptr) {
    assert_true(!items_returned);
    REX_KERNEL_STATE()->CompleteOverlappedDeferredEx(run, overlapped_ptr);
    return X_ERROR_IO_PENDING;
  } else {
    assert_always();
    return X_ERROR_INVALID_PARAMETER;
  }
}

u32 XamEnumerate_entry(u32 handle, u32 flags, mapped_void buffer, u32 buffer_length,
                       mapped_u32 items_returned, ppc_ptr_t<XAM_OVERLAPPED> overlapped) {
  // pgr4-nx (2026-12-05): 0, not uninitialised. xeXamEnumerate returns early (an invalid handle) without writing it,
  // and it is still copied to the game's count below. PGR4's marketplace check enumerates a handle from
  // XamCreateEnumeratorHandle (not implemented: error 87, no handle; the game's `bge` takes 87 and then
  // X_ERROR_INVALID_HANDLE as success), so it read the count left on the host stack (17 in build 21ea6c56) and walked
  // 17 records of 208 bytes through its 2080-byte stack buffer, past the top of the thread's stack: a memory fault
  // at its DLC check ("it crashes when it checks for dlc").
  uint32_t dummy = 0;
  auto result =
      xeXamEnumerate(handle, flags, buffer, buffer_length,
                     !overlapped.guest_address() ? &dummy : nullptr, overlapped.guest_address());
  if (!overlapped && items_returned) {
    *items_returned = dummy;
  }
  return result;
}

// ncaa14-nx (2026-12-07; rexglue-sdk 3dcc18b, NCAAFootball14Recomp): an empty enumerator instead of a refusal (NCAA
// builds its custom-soundtrack playlist enumerator through it). arg5 is used for both item_size and extra_size: the
// argument order is not documented, and under either reading this cannot under-allocate.
u32 XamCreateEnumeratorHandle_entry(u32 user_index, u32 app_id, u32 open_message,
                                    u32 close_message, u32 item_size, u32 items_per_enumerate,
                                    u32 flags, mapped_u32 handle_out) {
  REXKRNL_DEBUG(
      "XamCreateEnumeratorHandle(user={:08X} app={:08X} open={:08X} close={:08X} "
      "item_size={} items_per_enum={} flags={:08X} out={:08X})",
      user_index, app_id, open_message, close_message, item_size, items_per_enumerate, flags,
      handle_out.guest_address());

  if (!handle_out.guest_address()) {
    return X_ERROR_INVALID_PARAMETER;
  }

  auto e = make_object<XStaticUntypedEnumerator>(REX_KERNEL_STATE(), items_per_enumerate,
                                                 item_size);

  // Callers hand the app the region immediately after X_KENUMERATOR as
  // scratch, so the extra area must actually be allocated.
  void* extra = nullptr;
  auto result =
      e->Initialize(user_index, app_id, open_message, close_message, flags, item_size, &extra);
  if (XFAILED(result)) {
    return result;
  }
  if (extra && item_size) {
    std::memset(extra, 0, item_size);
  }

  // No items are appended: this host has no custom soundtrack. XamEnumerate
  // reports X_ERROR_NO_MORE_FILES, which is what the guest expects.
  *handle_out = e->handle();
  return X_ERROR_SUCCESS;
}

u32 XamGetPrivateEnumStructureFromHandle_entry(u32 handle, mapped_u32 out_object_ptr) {
  auto e = REX_KERNEL_OBJECTS()->LookupObject<XEnumerator>(handle);
  if (!e) {
    return X_STATUS_INVALID_HANDLE;
  }

  // Caller takes the reference.
  // It's released in ObDereferenceObject.
  e->RetainHandle();

  if (out_object_ptr.guest_address()) {
    *out_object_ptr = e->guest_object();
  }

  return X_STATUS_SUCCESS;
}

}  // namespace xam
}  // namespace kernel
}  // namespace rex

REX_EXPORT(__imp__XamEnumerate, rex::kernel::xam::XamEnumerate_entry)
REX_EXPORT(__imp__XamCreateEnumeratorHandle, rex::kernel::xam::XamCreateEnumeratorHandle_entry)
REX_EXPORT(__imp__XamGetPrivateEnumStructureFromHandle,
           rex::kernel::xam::XamGetPrivateEnumStructureFromHandle_entry)
