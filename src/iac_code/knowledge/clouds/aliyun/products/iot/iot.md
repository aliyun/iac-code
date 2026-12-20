# 物联网平台 IoT

阿里云物联网平台是一体化设备接入与管理服务：设备数据采集上云、规则引擎流转数据、云端下发指令到设备端，并提供物模型定义、数据结构化存储与远程调试、监控、运维（[什么是物联网平台](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)、[产品文档](https://help.aliyun.com/zh/iot/)）。

## 资源选型

- `ALIYUN::IOT::Device`：在已有产品下注册（新建）设备身份，不是只读查询。**注册不等于可通信**：仅为已具备接入能力的设备预配身份时注册即达目标；要求端到端上报或远程控制时，注册只产出 `IotId`、`DeviceSecret` 等身份与密钥，其余链路须自行开发，见[注册设备与身份管理](knowledge://clouds/aliyun/products/iot/device-registration.md)。
- `ALIYUN::IOT::DeviceGroup`：在实例下新建设备分组（创建资源，非只读查询），把设备按业务归组，**建组不自动把设备入组**，且只在部分地域可建，选型先确认目标地域。`GroupName` 必填、创建后不可原地改名，命名约束独立于设备名与规则名，**设备名不能未经验收直接沿用**，不合规名称须在创建前改用合规名称；可建地域、命名条件、实例与父组依赖、输出见[创建设备分组与命名验收](knowledge://clouds/aliyun/products/iot/device-group.md)。
- `ALIYUN::IOT::Rule`：规则引擎规则，对产品或设备 Topic 上报数据做 SQL 筛选并转发到其他云服务或 Topic；绑定与联动见[数据流转规则与设备联动](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)。
- 只注册身份用 Device，组织设备归组用 DeviceGroup，流转上报数据再加 Rule；三类资源都不创建产品，其他 IOT 类型查官方 ROS 资源目录。

## 关键约束与查阅

- 依赖链：已有产品（`ProductKey`）→ Device → Rule；DeviceGroup 依赖目标实例（子分组另依赖已有父组 `SuperGroupId`），不依赖产品。Device 的地域、实例、命名、LoRaWAN、注册后不可更新，Rule 的数据源、转发、实例约束，以及 DeviceGroup 的创建前命名验收与归属依赖见对应专题。
- 字段以官方 ROS schema 为准（产品帮助文档已标注停止维护），不按 API/SDK 名推断；创建与只读查询返回属性分别核对。属性名与输入参数名分层核对，参数命名、类型与必填的生效条件、未覆盖字段、截断约束、查证顺序与校验边界见[核对资源定义与输出](knowledge://clouds/aliyun/products/iot/schema-validation.md)。
- 通用 ROS 骨架与函数见[ROS 模板共享最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)，参数元数据见[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。其他产品见[产品导航](knowledge://clouds/aliyun/products/index.md)。
