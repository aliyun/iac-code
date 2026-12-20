# 物联网平台 IoT（ALIYUN::IOT）产品指南

物联网平台用于设备安全接入、设备管理、数据采集上云、规则引擎数据流转和云端指令下发（[官方产品概述](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)）。ROS 模板中，`ALIYUN::IOT::Device` 注册设备，`ALIYUN::IOT::DeviceGroup` 创建设备分组，`ALIYUN::IOT::Rule` 创建 Topic 数据处理与转发规则，`ALIYUN::IOT::RuleAction` 为规则创建独立管理的转发动作。

## 核心选型

- **`ALIYUN::IOT::Device`**：需要让栈管理设备生命周期，或需要引用 `IotId`、`DeviceName`、`ProductKey` 等输出时使用。设备必须挂在已存在的产品下；调用方已提供可用设备标识且不需要栈管理生命周期时，优先复用该设备，不重复创建同用途资源。设备属性均不支持原地更新，改值只能按替换重建处理，迁移时未请求改动的配置必须逐字保留。字段、实例条件、输出与凭据处理见[设备注册与凭据](knowledge://clouds/aliyun/products/iot/device-registration.md)，可修改范围、保留清单与引用影响见[设备配置迁移与既有配置保护](knowledge://clouds/aliyun/products/iot/device-config-migration.md)。
- **`ALIYUN::IOT::DeviceGroup`**：需要由栈在已有物联网实例下新建设备分组层级（子分组还依赖已存在的父组），或下游要引用系统生成的 `GroupId` 时使用；调用方已给出可用分组 ID 且不要求栈管理生命周期时复用该分组。分组不接收 `ProductKey`；官方属性表中只有 `GroupDesc` 允许原地更新，仅改描述无需重建，改名、换父组或换实例会替换分组并更换 `GroupId`。创建前提、命名与描述长度折算、改描述前的排查与迁移核对见[设备分组创建与描述变更排查](knowledge://clouds/aliyun/products/iot/device-group.md)。
- **`ALIYUN::IOT::Rule`**：需要对产品或设备 Topic 上报的数据执行 SQL 处理、筛选或转发到其他云产品时使用。仅注册设备或仅下发指令时，不要为了“能力完整”额外创建规则。Topic 类型、占位符、JSON／BINARY、SQL 片段与启用条件见[规则与数据转发](knowledge://clouds/aliyun/products/iot/rule-and-forwarding.md)。
- **`ALIYUN::IOT::RuleAction`**：动作需要绑定已有规则、独立管理生命周期或跨栈复用时使用。规则和动作同栈创建且无需单独管理时，可使用 `Rule` 内嵌的 `Properties.RuleAction` 列表，避免同一规则重复创建动作。内嵌与独立资源的字段类型差异见[规则与数据转发](knowledge://clouds/aliyun/products/iot/rule-and-forwarding.md)。
- 产品通常跨栈复用，由调用方提供 `ProductKey` 和实例标识。确需同栈创建产品时，使用官方产品资源并核对其 schema；不要从 Device、Rule 或 RuleAction 的字段推断产品创建写法。

## 资源关系与操作判断

- 依赖方向是“已有产品（`ProductKey`）→ Device → Rule → RuleAction”。这些资源不创建产品；可在物联网平台控制台查看产品，或用[QueryProductList](https://help.aliyun.com/zh/iot/developer-reference/api-f8df77)分页查询当前账号下产品及其 `ProductKey`。
- 引用同栈设备时，优先用 `Fn::GetAtt` 引用其 `ProductKey`、`DeviceName` 等输出，让 Rule 获得隐式依赖；隐式依赖不能表达的顺序关系再补充 `DependsOn`。不要靠资源书写顺序或硬编码运行期生成的设备名。
- 使用非公共实例时，同栈 IoT 资源应指向同一 `IotInstanceId`，避免设备、规则和动作落在不同实例。各资源对实例字段的条件不完全相同，采用前按对应资源 schema 核对。
- 复用已有规则或动作前，核对产品、实例、Topic、数据格式、SQL 与动作目的地是否仍满足业务要求；Rule 与 RuleAction 的存量更新语义本组文档未覆盖。
- 改写或迁移既有设备声明时先读[设备配置迁移与既有配置保护](knowledge://clouds/aliyun/products/iot/device-config-migration.md)：只调整被授权的项，其余资源、参数、条件与输出逐字保留，并逐字段核对变更牵动的下游引用；新建设备的字段取值与凭据处理再查[设备注册与凭据](knowledge://clouds/aliyun/products/iot/device-registration.md)。
- 字段核对顺序（专题已覆盖且无冲突的字段不再重复联网）、查证工具选择与失败后的重试判断（含接口元数据查询失败的处理）、`Ref`／`Fn::GetAtt` 合法路径、既有命名保留和验证边界见[ROS schema 与引用核对](knowledge://clouds/aliyun/products/iot/schema-verification.md)。

## 相关导航

- [ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：跨产品通用的模板结构与写法。
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：跨产品通用的参数定义与元数据规范；IoT 侧的参数命名与元数据取舍见[ROS schema 与引用核对](knowledge://clouds/aliyun/products/iot/schema-verification.md)。
- [阿里云产品索引](knowledge://clouds/aliyun/products/index.md)：跨产品选型入口。
