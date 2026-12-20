# 注册设备与身份管理（ALIYUN::IOT::Device）

返回[物联网平台 IoT 入口](knowledge://clouds/aliyun/products/iot/iot.md)。字段以官方资源文档为准（[中文站](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)、[国际站](https://www.alibabacloud.com/help/en/ros/developer-reference/aliyun-iot-device)）；未覆盖字段按[核对资源定义与输出](knowledge://clouds/aliyun/products/iot/schema-validation.md)查证，不写入未验证值。

## 适用场景与交付边界

本资源在已有产品下注册新设备身份，产出 `IotId`/`DeviceSecret` 等凭据供设备端接入配置、规则数据源或业务系统消费；只读取已有设备改用只读查询资源或平台 API。注册不生成设备端固件、业务服务器、数据库或 App，真实接入还取决于产品与实例状态；模板校验或部署成功不等于设备已上线、可上报、可被控。

- **仅预配身份即够**：设备已具备接入能力，固件、连接与凭据使用由其他交付项完成。
- **要求端到端上报或远程控制**：须自行完成设备端开发、云端服务器开发（含云端 SDK 配置）、数据库创建、手机 App 开发，并自定义设备消息与处理逻辑；注册资源不能替代（[什么是物联网平台](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)）。
- **上行**：设备经 MQTT 长连接用 Publish 发布 Topic 与 Payload 上报，再经 AMQP 消费组到业务服务器，或经云产品流转到 RDS、表格存储、函数计算等（常见示例，完整目标见官方概述）；消费组与流转规则不由本资源创建。
- **下行**：业务服务器调用基于 HTTPS 的云端 API `Pub` 向 Topic 发指令，平台再经 MQTT Publish 下发到设备端；没有业务服务端调用就没有下行指令。物模型、远程调试等平台侧能力（[产品文档](https://help.aliyun.com/zh/iot/)）不替代上述开发。
- **可注册地域**：中国（上海）、新加坡、日本（东京）、德国（法兰克福）、美国（硅谷）、美国（弗吉尼亚）。属部署地域限制，不是资源属性，不写入 `Properties`；目标地域不在列表内时先核对官方当前列表，再决定调整地域或改用其他接入方案。

## 注册条件与属性边界

- **产品**：`ProductKey` 是唯一 schema 必填属性，指向已存在的产品，全局唯一，可在控制台或 `QueryProductList` 核对；复用已有产品时传入其 `ProductKey`，同栈创建产品时先查其官方 GetResourceType schema 再引用输出建立依赖，不硬编码运行期才确定的值。
- **实例**：公共实例不指定 `IotInstanceId`，有实例 ID 的实例按官方资源文档要求传入（该条件在离线摘录中被截断，需要时查官方页面），不要一律省略或当作无条件必填；实例 ID 在控制台概览页查看，与同栈 `ALIYUN::IOT::Rule` 同一实例。
- **命名**：`DeviceName` 可选，4–32 字符（字母、数字与 `-._@:`，完整约束见官方文档），不指定时随机生成，与 `ProductKey` 组合为设备标识，需固定名称时显式指定或引用输出；`Nickname` 可选，4–64 字符（汉字、英文大小写字母、数字、下划线，汉字按 2 字符计），不指定时不生成别名（与 `DeviceName` 不同）。规则 `Name` 约束不同，见规则专题；分组 `GroupName` 另有独立命名约束，设备名不能未经验收直接沿用为分组名，见[创建设备分组与命名验收](knowledge://clouds/aliyun/products/iot/device-group.md)。
- **LoRaWAN**：创建 LoRaWAN 设备时 `DevEui` 与 `PinCode` 均必填，成对传入，`PinCode` 用于校验 DevEUI 合法性；普通设备不需要。
- **属性边界**：官方语法块仅 `DevEui`、`DeviceName`、`IotInstanceId`、`Nickname`、`PinCode`、`ProductKey` 六个属性，均为 String，派生输入参数类型随之为 String；参数名与必填的表达方式（含 `Required` 的实际效力）见[核对资源定义与输出](knowledge://clouds/aliyun/products/iot/schema-validation.md)。`LoraNodeType` 只出现在 `PinCode` 的官方描述里，不是本资源 ROS 属性，不写入 `Properties`。只写必填、条件必填与明确需要的属性。

## 注册后的变更边界

六个属性「允许更新」均为「否」（[资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device#reference-2317454)）：产品、实例、设备名与备注名、LoRaWAN 成对信息须在注册前定妥；注册后改名、换产品或实例、变更 `DevEui`/`PinCode` 都不能原地更新，只改模板 `Properties` 不会原地生效，需另行规划新注册或替换。

- **影响面**：`ProductKey`＋`DeviceName` 是设备标识，换产品或改名都会改变它；逐项核对 `IotId`、`DeviceName`、`ProductKey`、`IotInstanceId` 等输出的消费方——设备端使用的产品、设备名与 `DeviceSecret`，规则的产品与 `ShortTopic` 绑定，以及同实例约束（见[数据流转规则与设备联动](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)）。
- **不承诺未核实的结果**：「不允许更新」不等于 ROS 必然自动替换，也不代表旧设备删除、数据迁移或无损切换，不要假设替换沿用原 `IotId`/`DeviceSecret`；结论仅限 ROS 属性更新，控制台或管理 API 能否改名、迁移另查[产品文档](https://help.aliyun.com/zh/iot/)。

## 输出与引用

`Fn::GetAtt` 合法输出：`DeviceName`、`DeviceSecret`、`IotId`、`IotInstanceId`、`IpAddress`、`NickName`、`NodeType`、`ProductKey`、`ProductName`。

- `IotId` 是平台颁发的设备唯一标识，常作 Outputs 或下游引用目标；`Ref` 指向资源本身，不等同于读取输出属性，读取 `IotId` 等输出用 `Fn::GetAtt` 并按输出清单拼写。
- 输入是 `Nickname`、输出是 `NickName`（N 大写）；`DeviceSecret` 属敏感凭据，避免在 Outputs 中不必要暴露。
- `ProductKey`、`DeviceName` 输出供同栈规则拼接数据源，并自动建立规则对设备的隐式依赖。
- 若 Device 受 `Condition` 控制，依赖其输出的 Outputs 也应绑定同一 `Condition`，避免条件不成立时引用未创建资源；条件函数与操作数顺序按所用 ROS 模板约定核对。
- 创建与只读查询支持的返回属性不同，分别核对官方 schema；不要用输入参数替代资源返回值，也不要把其他资源（如 Rule）的输出套用到 Device。
