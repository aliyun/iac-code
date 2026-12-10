# 云原生API网关（APIG）

云原生API网关集流量网关、微服务网关与安全网关于一体，是高性能、高可用的统一 API 入口，用于把固定地址、注册中心、函数计算、AI 服务等后端接入统一入口并对外提供 API（[什么是云原生API网关](https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/product-overview/what-is-cloud-native-api-gateway)）。本页覆盖 ROS 资源 `ALIYUN::APIG::Service`（在已有网关下登记后端服务）与数据源 `DATASOURCE::APIG::Service`（只读查询已有服务），字段约束以官方 ROS 资源文档与 GetResourceType 属性摘要为准。网关实例本身及其他 APIG 资源类型未在离线材料中核实，使用前查官方文档或 GetResourceType，不要凭猜测补写。

## 核心选型：新建服务还是复用已有服务

- **本栈新建服务**：用 `ALIYUN::APIG::Service` 把后端来源登记为已有云原生API网关下的服务。`GatewayId`（string）必填，指向已有网关实例，该资源不创建网关；后端形态由 `SourceType` 决定，不同来源的条件必填项不同。接入前按[在网关下创建服务](knowledge://clouds/aliyun/products/apig/create-service.md)选择来源取值并补齐条件必填项。
- **复用或回读已有服务**：用 `DATASOURCE::APIG::Service` 按必填的 `ServiceId`（string）只读查询一个已有服务的详情，不创建、不修改服务，结果供 `Outputs` 与其他资源引用。服务生命周期不归本栈管理时，`ServiceId` 用 `Ref` 引用调用方提供的字符串参数，不要重复声明服务资源；本栈刚创建的服务如需回读，用 `Fn::GetAtt` 引用其 `ServiceId` 输出在同一模板内串接数据源。引用写法、依赖顺序、栈更新刷新策略与条件化查询见[查询与引用已有服务](knowledge://clouds/aliyun/products/apig/query-service.md)。

同栈依赖链：网关 ID（参数或已有实例）→ `ALIYUN::APIG::Service` → `DATASOURCE::APIG::Service` → `Outputs`。

## 改变设计结论的关键约束

- `ServiceId` 方向相反：服务资源侧仅是 `Fn::GetAtt` 输出属性，不能写入其 `Properties`；数据源侧是必填输入属性。
- 各来源的条件必填项、地址列表长度限制与来源类型的读出方式只在上述两个专题说明；官方摘要标注“可选”的字段仍可能条件必填，不要据标注省略。

以上约束依据官方资源文档：[ALIYUN::APIG::Service](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service)、[DATASOURCE::APIG::Service](https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service)。

## 字段核实与工具选择

专题未覆盖或注明截断的字段（如 `Addresses` 列表项结构、`AiServiceConfig` 内部字段、`RefreshOptions` 的 `Always` 语义），按[字段核验与工具选择](knowledge://clouds/aliyun/products/apig/schema-verification.md)给出的查询顺序和当前实际可用的工具核实；该页同时说明文档搜索与元数据接口故障时的处理方式，以及模板校验的云端调用与离线降级。无法核实时如实标注未核实，不引入猜测的属性值、产品范围或部署结论，也不据此放弃必填项核对。

## 相关导航

- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 模板通用规范、命名与引用规则、校验/部署链路，生成模板前必读。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数规范（AssociationProperty、Label、分组）。
- [产品导航](knowledge://clouds/aliyun/products/index.md)：产品归属与相关专题。
