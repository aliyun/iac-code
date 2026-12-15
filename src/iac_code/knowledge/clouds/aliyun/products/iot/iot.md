# 物联网平台 IoT（ALIYUN::IOT）产品指南

物联网平台用于设备接入、设备管理、数据安全通信、消息订阅、消息转发和数据服务，支持设备数据上云与云端指令下发（[官方产品概述](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)）。ROS 模板中用 `ALIYUN::IOT::Device` 注册设备，用 `ALIYUN::IOT::Rule` 为指定产品或设备 Topic 创建数据处理与转发规则。

## 核心选型

- 栈管理设备生命周期或需设备输出时声明 `ALIYUN::IOT::Device`；设备已存在只需引用时复用调用方给出的设备标识，不重复创建。
- 对设备 Topic 上报数据做 SQL 处理或转发到其他云产品时声明 `ALIYUN::IOT::Rule`；仅注册设备不建规则，仅建规则不建设备，除非需引用设备输出。
- 产品通常跨栈复用，由调用方提供 `ProductKey` / `IotInstanceId`；确需同栈创建产品时用官方产品资源并核对 schema，不从 Device 或 Rule 字段推断。

## ALIYUN::IOT::Device：注册条件与排查

常用注册判断本节给全，仅读本页即可决策，不必为这些结论联网复核（[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device)供溯源与未覆盖字段）；需要地域 ID 对照、完整命名字符集、完整输出清单或分步核对动作时，才读[设备注册排查专题](knowledge://clouds/aliyun/products/iot/device-registration-troubleshooting.md)。

- 注册仅支持六个地域：中国（上海）、新加坡、日本（东京）、德国（法兰克福）、美国（硅谷）、美国（弗吉尼亚）。部署前核对栈的实际部署地域，不是产品或实例展示的地域。
- 地域不符时二选一，不要原样部署：改选受支持地域，或栈内不再注册新设备、改为引用既有设备；此时先改命名、实例 ID 或密钥都无效。
- 注册失败按顺序排查：地域 → 产品标识（`ProductKey`）→ 实例条件（`IotInstanceId`）→ LoRaWAN 条件字段（`DevEui`/`PinCode`）→ 命名（`DeviceName`/`Nickname`）。
- `ProductKey` 必填，指向当前账号下已存在的产品（控制台或 `QueryProductList` 核对）；Device 不创建产品。
- `IotInstanceId`：公共实例不指定；非公共实例传实例 ID，设备须与所属产品同实例，同栈设备与规则保持同一实例。
- 创建 LoRaWAN 设备时 `DevEui` 与 `PinCode` 必须同时提供，普通设备不写入这两个条件属性。
- 输入属性全部为 String，`DevEui` 形似数字也不是整数类型。`Fn::GetAtt` 常用 `IotId`（设备唯一标识）、`DeviceName`、`ProductKey`；输出名 `NickName` 与输入属性 `Nickname` 大小写不同；`DeviceSecret` 为敏感设备密钥，除非明确要求不要暴露到 `Outputs`。
- 每个属性只绑定为其供值的参数或资源输出，启用开关等控制参数与 Rule 的输入不得误绑到 Device 属性。

## ALIYUN::IOT::Rule：数据处理与转发规则

为指定产品或设备 Topic 创建 SQL 处理与转发规则；依赖目标产品与设备已存在，规则不创建产品或设备。`Name`、`ShortTopic`、`TopicType`/`DataType`、`RuleAction`/`StartRule` 与输出属性等配置判断见[规则数据转发专题](knowledge://clouds/aliyun/products/iot/rule-data-forwarding.md)及[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule#concept-2009055)。

## 资源关系与操作决策

- 依赖链：已有产品（`ProductKey`）→ 设备（`ALIYUN::IOT::Device`）→ 规则（`ALIYUN::IOT::Rule`）。引用同栈设备用 `Fn::GetAtt` 取设备输出建立隐式依赖，表达不了的顺序再用 `DependsOn`。
- 需实际设备名时显式引用设备输出（省略 `DeviceName` 时输入参数值不等于最终设备名），不靠书写顺序或硬编码。
- 复用已有规则先确认产品、实例、Topic、SQL、动作满足业务要求；存量规则更新语义修改前核对官方文档。
- 未覆盖字段、嵌套结构与版本差异先查官方资源 schema，不凭字段名或 API/SDK 参数推断 ROS 层级。

## 相关导航

- [ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)
- [阿里云产品索引](knowledge://clouds/aliyun/products/index.md)
