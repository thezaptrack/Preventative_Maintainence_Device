// Copyright 2008-2021 Seeed Studio(STU)
//
// Licensed under the Apache License, Version 2.0 (the "License");
// you may not use this file except in compliance with the License.
// You may obtain a copy of the License at
//
//     http://www.apache.org/licenses/LICENSE-2.0
//
// Unless required by applicable law or agreed to in writing, software
// distributed under the License is distributed on an "AS IS" BASIS,
// WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
// See the License for the specific language governing permissions and
// limitations under the License.
//
// Created by Dmitry Maslov 8/23/2021 
// Adapted from Arduino PDM library

#include "mic.h"
#include "hardware/base_mic.h"

// These files are included conditionally based on architecture
#ifdef ARDUINO_ARCH_NRF52840
#include "hardware/nrf52840_adc.h"
#endif

#ifdef WIO_TERMINAL
#include "hardware/dma_adc.h"
#endif

#ifdef ARDUINO_SILABS
#include "hardware/mg24_adc.h"
#endif
