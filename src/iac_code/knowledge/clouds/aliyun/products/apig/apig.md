# 云原生API网关（APIG）

云原生API网关集流量网关、微服务网关与安全网关于一体，是高性能、高可用的统一 API 入口，用于把固定地址、注册中心、函数计算、AI 服务等后端接入统一入口并对外提供 API（[什么是云原生API网关](https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/product-overview/what-is-cloud-native-api-gateway)）。本页覆盖 ROS 资源 `ALIYUN::APIG::Service`（在已有网关下登记后端服务）与数据源 `DATASOURCE::APIG::Service`（只读查询已有服务），字段约束以官方 ROS 资源文档与 GetResourceType 属性摘要为准。网关实例本身及其他 APIG 资源类型未在离线材料中核实，使用前查官方文档或 GetResourceType，不要凭猜测补写。

## 核心选型：新建服务还是复用已有服务

- **本栈新建服务**：用 `ALIYUN::APIG::Service`。`GatewayId` 必填，指向已有云原生API网关实例，该资源不创建网关。服务来源由 `SourceType` 决定，不同来源的条件必填项不同，接入前按[在网关下创建服务](knowledge://clouds/aliyun/products/apig/create-service.md)核对。
- **复用或回读已有服务**：用 `DATASOURCE::APIG::Service`，按必填的 `ServiceId` 只读查询一个已有服务的详情，不创建、不修改服务。服务生命周期不归本栈管理时，`ServiceId` 用 `Ref` 引用调用方提供的字符串参数，不要重复声明服务资源；本栈刚创建的服务如需回读，用 `Fn::GetAtt` 引用其 `ServiceId` 输出在同一模板内串接数据源，引用表达式本身建立隐式依赖（ROS 先创建服务、后执行查询）。引用写法、依赖顺序、栈更新刷新策略与条件化查询见[查询与引用已有服务](knowledge://clouds/aliyun/products/apig/query-service.md)。

## 改变设计结论的关键约束

- `ServiceId` 方向相反：服务资源侧仅是 `Fn::GetAtt` 输出属性，不能写入其 `Properties`；数据源侧是必填输入属性。
- `SourceType` 仅是数据源的输出属性；对服务资源执行 `Fn::GetAtt` 取 `SourceType` 不合法，需要来源类型时经数据源查询。
- `ServiceName`、`GroupName` 在官方摘要中标注可选，实为按 `SourceType` 条件必填（`VIP`/`DNS`/`AI` 必填 `ServiceName`；`MSE_NACOS` 必填 `GroupName`），不要因“可选”漏填。
- `Addresses` 为服务地址列表，长度上限 10；列表项内部结构离线材料未覆盖，使用前查官方 schema。

以上约束依据官方资源文档：[ALIYUN::APIG::Service](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service)、[DATASOURCE::APIG::Service](https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service)。

## 字段核实与工具选择

1. 先读本页做选型，再按需读专题获取属性条件、输出清单与引用写法。
2. 任务必需但专题未覆盖或注明截断的字段，查官方 schema：GetResourceType 属性摘要（`ResourceType` 传 `ALIYUN::APIG::Service` 或 `DATASOURCE::APIG::Service`）。当前工具列表提供 `aliyun_api` 时用 `aliyun_api(product="ros", action="GetResourceType", params={"ResourceType": "<资源类型>"})`；只提供 `aliyun_api_doc` 等元数据接口时改用实际可用的工具，不要调用不存在的工具。官方文档搜索用 `aliyun_doc_search`（ROS 传 category_id=28850）。
3. 文档搜索出现 DNS 解析失败等网络错误属环境问题：不要反复重试同一搜索，改用本页与专题的离线官方知识及实际可用的元数据接口。
4. API 元数据接口提示临时不可用时，按错误提示短暂等待后对同一调用重试一次；仍失败则如实报告临时故障并把相关字段标注为未核实，不得据此认定接口或资源不受支持，也不得据此放弃必填项核对或引入猜测的属性值与部署结论。
5. 模板校验：提供 `aliyun_api` 的环境可用 `aliyun_api(product="ros", action="ValidateTemplate", params={"TemplateURL": <模板文件路径>})`，`TemplateURL` 支持当前工作目录内的本地文件路径，避免把大模板内容直接作为参数传递；无云端 API 工具时完成离线 JSON 与结构校验，云端校验交由宿主环境执行。

## 相关导航

- [在网关下创建服务](knowledge://clouds/aliyun/products/apig/create-service.md)：按 `SourceType` 的条件必填、写入范围、配置边界与资源输出。
- [查询与引用已有服务](knowledge://clouds/aliyun/products/apig/query-service.md)：数据源引用写法、依赖顺序、`RefreshOptions`、条件化查询与输出差异。
- [ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)：ROS 模板通用规范、命名与引用规则、校验/部署链路，生成模板前必读。
- [template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)：参数规范（AssociationProperty、Label、分组）。
- [产品导航](knowledge://clouds/aliyun/products/index.md)：产品归属与相关专题。
