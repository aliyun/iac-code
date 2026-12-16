# 物联网平台 IoT

阿里云物联网平台是一站式设备托管服务，支持海量设备安全接入与高效管控：设备数据采集上云、规则引擎流转数据、云端数据下发设备端，并提供物模型定义、数据结构化存储与远程调试、监控、运维（[什么是物联网平台](https://help.aliyun.com/zh/iot/product-overview/what-is-iot-platform)、[产品文档](https://help.aliyun.com/zh/iot/)）。

## 资源与按需阅读

用 ROS 编排时常用两类资源，配置判断各自成页，只读任务涉及的那一页：

- `ALIYUN::IOT::Device`：在已有产品下注册一台设备，产出平台设备身份（`IotId` 等）。命名、实例归属、LoRaWAN 接入与输出引用见[注册设备与身份管理](knowledge://clouds/aliyun/products/iot/device-registration.md)。
- `ALIYUN::IOT::Rule`：创建规则引擎规则，对产品或设备 Topic 上报的数据做 SQL 筛选并转发。数据源绑定、转发动作与设备联动见[数据流转规则与设备联动](knowledge://clouds/aliyun/products/iot/rule-forwarding.md)。
- 其他 IOT 资源类型按需查官方 ROS 资源目录。

## 核心选型

- **先有产品，再有设备**：依赖链为已有产品（`ProductKey`）→ 设备 → 规则，两类资源都不创建产品。复用已有产品时由调用方参数传入 `ProductKey`；同栈创建产品时先查产品资源的官方 ROS schema，再用资源引用建立依赖，不硬编码运行期才确定的值。
- **实例选择**：公共实例可省略 `IotInstanceId`；实例有 ID（如企业版实例）时必填。同栈的设备与规则指向同一实例，完整条件与查看方式见设备专题。
- **接入方式**：普通设备只需产品与命名信息；创建 LoRaWAN 设备时 `DevEui` 与 `PinCode` 均必填，属性边界与传参方式见设备专题。
- **地域与用途**：注册设备有地域限制，且本资源是注册（新建）动作而不是查询已有设备；部署地域是否支持、只读场景如何替代见[注册设备与身份管理](knowledge://clouds/aliyun/products/iot/device-registration.md)。
- **首次注册还是注册后变更**：Device 用于注册设备；已注册设备要改设备名或备注名、换所属产品或换实例时，这些属性不支持更新，不能按原地更新设计，应另行规划新注册或替换并核对设备身份与下游引用，判断与核对项见[注册设备与身份管理](knowledge://clouds/aliyun/products/iot/device-registration.md)。
- **是否加规则**：只注册设备用 Device，要流转设备上报数据再加 Rule；只要求其中一类资源时仅声明该类资源，不为套用示例额外声明另一类。

## 关键约束

- schema 必填不等于运行完整：必填齐备只保证结构能通过校验，设备能否接入、规则能否转发还取决于其余按需配置的属性与云端真实状态。
- 产品帮助文档已标注停止维护；字段必填性、枚举与嵌套结构以 ROS `GetResourceType` 与官方资源 schema 为准，不凭记忆或 API/SDK 参数名推断 ROS 属性名与层级。未覆盖或无法确认的字段先查 schema，仍不确定就如实说明，不写入未验证的属性值。
- 字段查证离线优先：专题已核实的字段及其官方出处链接可直接使用，不必为已覆盖字段再联网复核；只有未覆盖字段才在线查证。工具选择、查询顺序、重试与 `ValidateTemplate` 流程见[查询资源 Schema 与校验模板](knowledge://clouds/aliyun/products/iot/schema-validation.md)；未实际执行的校验不得宣称已通过。

## 共享页

- [ROS 模板共享最佳实践](knowledge://clouds/aliyun/products/ros/ros-template.md)：资源引用、`DependsOn`、常用函数、条件部署（`Conditions` + `Fn::Equals`，资源与相关 Outputs 绑定同一 `Condition`）与 Outputs。
- [参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)：`AssociationProperty`/`AssociationPropertyMetadata` 等参数元数据与参数化写法；调用方明确要求参数元数据或参数化规则时再读，未要求时不必通读。
- [产品导航](knowledge://clouds/aliyun/products/index.md)。
