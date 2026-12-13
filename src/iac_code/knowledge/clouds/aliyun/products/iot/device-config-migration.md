# IoT 设备配置迁移与既有配置保护

本文说明迁移或改写既有 `ALIYUN::IOT::Device` 声明时哪些改动可行、哪些既有配置必须逐字保留，以及字段变更会牵动哪些下游引用。返回[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)。

## 何时采用

- 把旧草稿或未上线模板中的设备声明迁到交付阶段、把某个属性改绑到调用方新提供的输入、切换资源与输出的启用条件时，按本页判断改动边界。
- 评估既有设备能否按新需求调整（改名、换产品、换实例、改备注名）时，先看下面的可修改范围。
- 新建设备的字段取值与凭据处理见[设备注册与凭据](knowledge://clouds/aliyun/products/iot/device-registration.md)；Topic、SQL 与动作配置见[规则与数据转发](knowledge://clouds/aliyun/products/iot/rule-and-forwarding.md)。

## 可修改范围：设备属性不支持原地更新

- [官方 Device 属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)把 `DeviceName`、`IotInstanceId`、`ProductKey`、`PinCode`、`DevEui`、`Nickname` 的“允许更新”全部标为否。Device 没有任何属性支持原地更新，备注名也不例外。
- 属性不支持直接修改时，ROS 只能通过[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)删除资源后重新创建，资源物理 ID 变化，并需要在更新资源栈时显式开启替换更新。对 Device 而言重建就是重新注册一台设备，`IotId` 与 `DeviceSecret` 随之变化，旧凭据不再对应新设备。
- 判断标准是“属性的最终解析值是否变化”，不是“模板文本是否变化”。取值等价的引用改写、把资源或输出挂到另一个既有条件，属于编排层调整；属性解析值变化则是设备身份变更请求，必须说明重建影响并取得业务确认。
- 切换资源或输出的启用条件时，把 `Condition` 指向模板中已有的条件名，不新造同义条件，也不改写既有条件表达式。引用按条件创建的资源的输出，应挂与资源相同的条件（[官方 Conditions 说明](https://help.aliyun.com/zh/ros/user-guide/conditions)的示例对资源与其输出使用同一 `Condition`）；只切换资源的条件而不同步引用它的输出，条件为 false、资源未创建时输出将无法解析。
- 只想改设备名或备注名而不换设备时，不要靠改模板实现。先在栈外按物联网平台的设备管理能力处理（[官方文档入口](https://help.aliyun.com/zh/iot/)），核对具体接口后再评估模板与云端的漂移。

## 未被请求改动的内容逐字保留

迁移和改绑以原始模板为基线，授权改动之外的内容保持原样：

- 其他资源整块：`Type`、`Properties`、`Condition`、`DependsOn`、`Metadata` 等一律不动。
- `Parameters` 的全部定义：参数名、`Type`、`AllowedValues`、`Default`、`Description`、约束以及 `AssociationProperty`／`AssociationPropertyMetadata` 等元数据。改绑后不再被引用的旧参数同样保留，除非用户明确要求删除。
- `Conditions` 的全部定义：包括切换后不再被引用的条件，函数名与操作数顺序保持原样。
- `Outputs`：输出名称、`Value` 表达式（含 `Fn::GetAtt` 的属性名与大小写）与 `Condition`，仅改动被授权的项。
- `ROSTemplateFormatVersion`、资源逻辑 ID，以及未授权改动的 `Ref`／`Fn::GetAtt`／`Fn::Join` 等引用表达式的目标与字面值，不为贴合示例而改写。
- 改绑只改被点名的那一处引用；名称相近的参数不要顺手合并、重命名或当作冗余清理。
- 通用模板规范不构成改动授权：[ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)要求输出定义 `Label`，但迁移既有模板时不要为“补齐规范”给既有输出新增 `Label` 等未请求字段，也不要补写参数元数据；未被请求的字段既不添加也不删除。
- 属性的省略也是既有配置：省略 `DeviceName` 表示沿用系统随机生成的名称，省略 `Nickname` 表示没有备注名；未经请求不要把运行期生成值补写进模板，也不要删除或改写已有字段。

## 字段变更影响的下游引用

- `DeviceName`：与 `ProductKey` 组合标识设备，并参与 Topic 拼接。变更会影响 Rule 的 `ShortTopic`（`${deviceName}` 占位符或用 `Fn::Join`／`Fn::Sub` 引用的设备名）、`REPUBLISH` 等动作配置中引用该设备名的 Topic、设备端订阅与发布的 Topic 以及服务端下发目标；精确匹配设备名的规则会失配，用 `+` 匹配产品下所有设备的规则不受单个设备名影响；原由系统随机生成的设备名，重建后也会变化。
- `ProductKey`：决定设备归属产品，直接改变规则的作用范围与 Topic 前缀。产品标识变化后，原有规则可能不再覆盖该设备。
- `IotInstanceId`：决定设备落在哪个实例。同栈 Device、Rule、RuleAction 需指向同一实例，只改其中之一会让转发链路断在不同实例；独立 RuleAction 的实例条件与 Device 不同，按各自 schema 核对。
- `Nickname`：只是备注名，但同样不可原地更新，为改备注名而改模板会触发设备重建。引用备注名时使用输出 `NickName`，与输入属性大小写不同。
- `DevEui` 与 `PinCode`：LoRaWAN 设备的身份与校验值，变更等于换一台设备；`PinCode` 用于校验 `DevEui`，两者要成对核对。
- 输出 `IotId` 与 `DeviceSecret`：业务侧引用和凭据分发的锚点。设备重建后两者都会变化，下游输出消费方、设备端配置与授权流程必须同步；`DeviceSecret` 不写入公开输出或日志。

## 迁移核对流程

1. 以原始模板为基线列出授权改动清单：改哪个资源的哪个属性引用、切换哪些条件。
2. 逐项比对差异，授权项之外不得出现增删改；被保留的参数、条件与输出逐个回读确认。
3. 核对切换后的 `Condition` 指向模板既有条件名，且被切换资源与引用它的输出挂同一条件。
4. 核对每处改绑目标确实是调用方为该资源指定的输入，不要误用同一模板中另一资源或另一用途的参数。
5. 核对输出属性仍在 Device 的官方 `Fn::GetAtt` 清单内（见[设备注册与凭据](knowledge://clouds/aliyun/products/iot/device-registration.md)）；引用路径的通用核对方法见[ROS schema 与引用核对](knowledge://clouds/aliyun/products/iot/schema-verification.md)。
6. 结构与引用可解析不等于云端接受。替换更新会改变设备身份与凭据，需业务确认后再执行。

## 易错点

- 把 `Nickname` 等属性当作可原地修改的字段随手改动，触发设备重建与凭据失效。
- 迁移时整体重写模板，丢失未被请求改动的资源、参数、条件或输出。
- 改绑后删除“看起来不再使用”的旧参数或旧条件。
- 改了设备名或产品标识，却不同步规则的 Topic 拼接与作用范围。
- 只改 Device 的实例标识，未同步同栈 Rule 与 RuleAction。

## 官方依据

- [ALIYUN::IOT::Device 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)
- [ROS 替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)
- [ROS 条件（Conditions）](https://help.aliyun.com/zh/ros/user-guide/conditions)
- [物联网平台官方文档入口](https://help.aliyun.com/zh/iot/)
