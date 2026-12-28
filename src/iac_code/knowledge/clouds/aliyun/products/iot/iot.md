# 物联网平台 IoT（ALIYUN::IOT）产品指南

物联网平台支持设备接入、数据上云、消息订阅与转发和云端指令下发（[官方产品概述](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)）。

## 核心选型

- 栈管理设备生命周期或需设备输出时声明 `ALIYUN::IOT::Device`；设备已存在只需引用时复用调用方给出的设备标识，不重复创建。
- 栈内新建设备分组时声明 `ALIYUN::IOT::DeviceGroup`；它只创建分组本身，不注册设备，也不替代数据转发规则。复用已有分组时引用调用方提供的分组 ID，不重复创建。
- 对设备 Topic 上报数据做 SQL 处理或转发到其他云产品时声明 `ALIYUN::IOT::Rule`；仅注册设备不建规则，仅建规则不建设备，除非需引用设备输出。
- 产品通常跨栈复用，由调用方提供 `ProductKey` / `IotInstanceId`；确需同栈创建产品时用官方产品资源并核对 schema，不从 Device 或 Rule 字段推断。

## ALIYUN::IOT::Device：设备注册

注册设备须提供当前账号下已有产品的 `ProductKey`。省略 `DeviceName` 时系统随机生成设备名，省略 `Nickname` 时系统不生成备注名。地域、实例、LoRaWAN 字段、名称约束与输出清单见[设备注册配置与排查专题](knowledge://clouds/aliyun/products/iot/device-registration-troubleshooting.md)和[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-device)。

调用方指定的属性即使可选也要逐项绑定。必填参数省略 `Default`，仅在明确要求时写 `Required` 等展示字段。

## ALIYUN::IOT::DeviceGroup：设备分组

分组 ID 用 `Fn::GetAtt` 读取 `GroupId`，实例 ID 另取 `IotInstanceId`。创建地域、父组依赖、更新及条件引用见[设备分组创建与标识交付专题](knowledge://clouds/aliyun/products/iot/device-group-creation-and-identifiers.md)和[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-devicegroup)。

## ALIYUN::IOT::Rule：数据处理与转发规则

规则依赖已有产品和设备。Topic、SQL、转发动作、启动条件及输出见[规则数据转发专题](knowledge://clouds/aliyun/products/iot/rule-data-forwarding.md)和[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-iot-rule#concept-2009055)。

## 资源关系与操作决策

- 依赖链：已有产品（`ProductKey`）→ 设备（`ALIYUN::IOT::Device`）→ 规则（`ALIYUN::IOT::Rule`）。引用同栈设备用 `Fn::GetAtt` 取设备输出建立隐式依赖，表达不了的顺序再用 `DependsOn`。
- 需实际设备名时显式引用设备输出（省略 `DeviceName` 时输入参数值不等于最终设备名），不靠书写顺序或硬编码。
- 复用已有规则先确认产品、实例、Topic、SQL、动作满足业务要求；存量规则更新语义修改前核对官方文档。
- 字段与输出结论先用对应专题已按官方正文核实的内容；已列明的必填属性与输出清单可直接作为交付依据，不为二次确认重复搜索或抓取同一官方页面。仅未覆盖字段、嵌套结构、版本差异或结论冲突再查官方资源 schema 或 `GetResourceType`，不凭字段名或 API/SDK 参数推断 ROS 层级。

## 相关导航

- [ROS 模板通用实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：需要条件、输出、依赖等通用模板结构写法时读。
- [模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：需要参数命名、类型与展示字段规则时读。
- [阿里云产品索引](knowledge://clouds/aliyun/products/index.md)：需要跨产品选型时读。
