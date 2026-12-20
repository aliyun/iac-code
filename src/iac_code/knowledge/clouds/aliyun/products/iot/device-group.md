# IoT 设备分组创建与描述变更排查

本文说明 `ALIYUN::IOT::DeviceGroup` 何时由栈新建或复用、依赖什么，以及修改已建分组（尤其是分组描述）前的排查顺序与变更边界。返回[物联网平台 IoT 产品指南](knowledge://clouds/aliyun/products/iot/iot.md)。

## 何时新建分组，何时复用

- 需要由 ROS 栈创建、更新或删除分组，或下游要引用系统生成的 `GroupId` 时，声明 `ALIYUN::IOT::DeviceGroup`。分组用于在实例内按业务维度组织设备层级，本身不注册设备、不创建产品或实例，也不配置数据转发；设备注册见[设备注册与凭据](knowledge://clouds/aliyun/products/iot/device-registration.md)，数据转发见[规则与数据转发](knowledge://clouds/aliyun/products/iot/rule-and-forwarding.md)。
- 调用方已给出可用分组 ID 且不要求栈管理其生命周期时，复用该分组，不重复创建同用途分组。
- 官方属性表只覆盖分组自身的名称、描述、父组与实例，不含设备成员列表。把设备加入或移出分组、查询分组成员属于物联网平台的分组管理操作，按[官方文档入口](https://help.aliyun.com/zh/iot/)核对接口后在栈外处理，不从 `ALIYUN::IOT::Device` 或 DeviceGroup 的属性推断入组写法。
- 只需要注册设备或配置数据转发时，不必为“资源关系完整”额外创建分组。

## 创建前提与依赖

- 实例：`IotInstanceId` 可选，公共实例不传入此参数；使用有实例 ID 的实例时填写该 ID，并与同栈其他 IoT 资源指向同一实例。各资源对实例字段的条件不完全相同，采用前按各自 schema 核对。
- 层级：`SuperGroupId` 是父组 ID，创建一级分组时省略。填父组时父组必须已存在；同栈创建父组用 `Fn::GetAtt` 引用其 `GroupId` 获得隐式依赖，跨栈复用时由调用方提供父组 ID。父子分组的实例归属要核对一致；官方摘录未给出跨实例父组的允许条件，需要时按官方资源页确认。
- 地域：官方资源页列出的可创建地域为上海、新加坡、日本（东京）、德国（法兰克福）、美国（硅谷）、美国（弗吉尼亚）；地域可用性以[官方资源页](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup)为准。
- 分组不接收 `ProductKey`，产品不是它的前置依赖；设备与规则的产品归属仍按[设备注册与凭据](knowledge://clouds/aliyun/products/iot/device-registration.md)核对。

## 命名合规

- `GroupName` 必填、String，长度为 4~30 个字符，可包含中文、大写字母、小写字母、数字和下划线（`_`），一个中文占两个字符，即纯中文名称最多 15 个汉字。合规按折算后的字符数核算，不是按汉字个数。
- 不要凭记忆补出连字符等未列出的字符或“必须以字母开头”之类附加规则。英文 schema 摘录的字符集未列出中文，跨语言表述不一致时以当前模板所依赖的资源 schema 为准，不自行合并成更宽松的规则；被截断的英文摘要不能用来推断完整字符集。
- 不要套用其他资源的命名约束：Device 的 `DeviceName` 是 4~32 个字符且字符集不同，Rule 的 `Name` 按 1~30 个字节计。

## 变更边界：只有描述可原地更新

- [官方 DeviceGroup 属性表](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup#reference-2317454)中，`GroupDesc` 的“允许更新”为是，是唯一允许原地更新的属性；`GroupName`、`SuperGroupId`、`IotInstanceId` 的“允许更新”均为否。
- 只改 `GroupDesc` 的解析值属于原地更新：正常执行栈更新即可，分组不重建，`GroupId` 不变，子组的 `SuperGroupId`、引用它的输出与下游资源无需调整。
- 改名、换父组、换实例都会触发[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)：旧分组删除、新分组重建，需要在更新资源栈时显式开启替换更新，系统重新生成 `GroupId`。引用旧分组 ID 的输出、子组的 `SuperGroupId` 与业务侧配置必须同步切换，取得业务确认后再执行。
- 判断标准是属性最终解析值是否变化，不是模板文本是否变化；取值等价的引用改写、把资源或输出挂到模板既有条件属于编排层调整。不可更新属性的解析值变化就是换分组请求，先说明 `GroupId` 更换的影响再执行。
- 迁移时未被授权改动的资源、参数、条件与输出，按[设备配置迁移与既有配置保护](knowledge://clouds/aliyun/products/iot/device-config-migration.md)的逐字保留清单核对（该页以 Device 为例，分组的可更新性按本页）。只想改名而不换分组时，先在栈外按物联网平台的分组管理能力核对接口，再评估模板与云端的漂移。

## 更新前排查：给已建分组改描述

适用场景：给已建分组追加或改写说明文字（尤其含中文），不动名称、层级与实例。按以下顺序排查：

1. **确认改的是描述**：目标属性是 `GroupDesc`（可选、可原地更新、长度不超过 100 个字符），不是 `GroupName`（必填、4~30 个字符、不可原地更新）。两者长度口径与字符集不同，改错属性会同时踩到命名约束与替换重建。
2. **按字符折算完整描述**：官方计数口径是一个中文占两个字符，用“汉字数 × 2 ＋ 其他字符数”折算，纯中文描述最多 50 个汉字。校验对象是提交后的完整描述值（既有描述＋追加片段），不是新增片段；只数汉字个数、只算追加片段或直接用字符串长度判断都会漏算并写出超限描述。例如已有 30 个汉字（折算 60 字符）再追加 25 个汉字，总长 110 字符即超限。中文以外的字符占用官方摘录未说明，接近上限时预留余量并按官方资源页核对。
3. **超限时精简描述文案**：不要把说明挪到 `GroupName`，也不要为通过校验顺带改动其他不可更新属性。长度超限是属性约束校验失败，不要误判成实例或权限问题。
4. **确认变更范围只有描述**：`GroupName`、`SuperGroupId`、`IotInstanceId` 与资源逻辑 ID 均未动时，只改描述是原地更新，无需删除重建，也不必更换分组。若栈更新把“只改描述”判为替换更新，先回读模板差异，核对是否顺带改动了名称、父组或实例，而不是直接接受重建。
5. **保留其余既有内容**：其他资源、参数、条件与输出按[设备配置迁移与既有配置保护](knowledge://clouds/aliyun/products/iot/device-config-migration.md)的清单逐字保留，不为改描述顺手清理“看起来不再使用”的定义。
6. **核对引用方式**：`GroupId` 由系统生成，下游一律经 `Fn::GetAtt` 输出引用，不硬编码；描述更新不改变 `GroupId`，既有引用无需调整。
7. **可选语义与验证边界**：描述可选，省略即不设置描述，不要为“字段完整”补写空描述，也不要把省略属性当作确定的“清空已有描述”手段，清空语义按官方定义与云端行为核对。长度与结构核对通过只证明模板可解析，不等于云端接受；执行更新后仍需回读分组描述确认结果。

## 输出与引用

- `Fn::GetAtt` 可用输出只有 `GroupId`（系统为分组生成的全局唯一标识符）与 `IotInstanceId`。`GroupName`、`GroupDesc` 是输入属性，不在输出清单内；需要展示描述时查分组查询接口或控制台。
- `GroupId` 不能由模板指定或预先推算，需要分组 ID 时取资源输出，不硬编码运行期生成值，也不用 `Ref` 指向资源自身替代返回值。局部写法形如 `{"Fn::GetAtt": ["<分组逻辑ID>", "GroupId"]}`，其中 `<分组逻辑ID>` 只是结构占位。
- `GroupName` 是名称不是标识符，不能当作 `SuperGroupId` 或业务侧分组 ID 使用。
- 创建型资源的输出清单与只读查询 API／数据源的返回字段不是同一集合，不能互相套用；引用路径的通用核对方法见[ROS schema 与引用核对](knowledge://clouds/aliyun/products/iot/schema-verification.md)。

## 易错点

- 按汉字个数当字符数写 `GroupDesc` 或 `GroupName`，或只核算追加片段、忽略既有描述，中文折算后超限导致校验失败。
- 把改描述当成需要删除重建的变更，白白更换分组并牵动 `GroupId` 引用。
- 改描述时顺带调整名称、父组或实例标识，把原地更新变成替换更新；或试图原地改名、换父组、换实例却未同步子组与下游引用。
- 硬编码或预测系统生成的 `GroupId`，用 `GroupName` 代替分组 ID，或用 `Fn::GetAtt` 取 `GroupDesc`、`GroupName` 等不在输出清单内的字段。
- 公共实例仍传入 `IotInstanceId`，或已购实例漏传导致分组落错实例；创建一级分组时填入不存在／跨实例的 `SuperGroupId`，或子分组遗漏 `SuperGroupId`。
- 把 Device“所有属性都不可原地更新”的结论套到分组上，或把分组描述可更新的结论套到 Device 的 `Nickname` 上。
- 查证工具网络失败后凭记忆补字符集、长度或必填性，而不是沿用已核对结论并标注未确认项。

## 官方依据

- [ALIYUN::IOT::DeviceGroup 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup)
- [ALIYUN::IOT::DeviceGroup 属性与返回值](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup#reference-2317454)
- [ROS 替换更新资源](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)
- [物联网平台官方文档入口](https://help.aliyun.com/zh/iot/)
