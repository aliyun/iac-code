# 函数计算 FC / FC3 ROS 参考

函数计算（Function Compute，FC）是事件驱动的全托管计算服务：上传代码后由平台准备计算资源并弹性可靠运行，提供日志、监控与报警。[产品入口](https://help.aliyun.com/zh/functioncompute/) · [产品概述](https://help.aliyun.com/zh/functioncompute/what-is-function-compute)。按目标函数现状选择体系，不因目录名改写旧版类型。

## 资源体系与复用边界

- FC3 用 `ALIYUN::FC3::*`：函数是一级实体，无 Service 层级，执行角色、日志、VPC 与公网出站配置在函数上。旧版 `ALIYUN::FC::*` 的 Function 从属于 Service，版本、别名与预留配置的定位属性不同，结构不可混用。[版本差异](https://help.aliyun.com/zh/functioncompute/feature-updates-in-function-compute-3)
- 附着已有函数时只声明入口或配置资源并传入名称，不重复创建函数；同栈新建才声明函数资源，用合法输出建立依赖。模板与离线校验不能证明库存、权限、配额、部署结果或运行时可达。

## FC3 函数、入口与运行策略

- **`ALIYUN::FC3::Function`**：创建函数并配置代码、运行时、入口、执行角色、日志、网络与层。ZIP 与自定义容器采用不同配置分支；已有函数无须在本栈重复声明。[函数配置与版本发布](knowledge://clouds/aliyun/products/fc3/fc3-function.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-function)
- **`ALIYUN::FC3::FunctionVersion`**：为已存在或同栈的 FC3 函数发布版本，`FunctionName` 定位目标；它不是旧版服务版本，也不能直接套用 `ALIYUN::FC::Alias`。[版本发布判断](knowledge://clouds/aliyun/products/fc3/fc3-function.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-functionversion)
- **`ALIYUN::FC3::LayerVersion`**：发布 FC3 层版本以复用依赖；层代码和运行时兼容性须另行核对，函数在自身 `Layers` 属性中引用层版本，不能照搬 `ALIYUN::FC::Layer` 的字段或输出。[层与依赖复用](knowledge://clouds/aliyun/products/fc3/fc-layer.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-layerversion)
- **`ALIYUN::FC3::Trigger`**：为函数建立定时、HTTP 或事件源入口；`FunctionName` 定位函数，`TriggerConfig` 必须匹配 `TriggerType`，`Qualifier` 用于选择版本或别名。执行角色与事件源调用角色不可混用。[事件入口与触发器](knowledge://clouds/aliyun/products/fc3/fc3-trigger.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-trigger)
- **`ALIYUN::FC3::AsyncInvokeConfig`**：独立配置函数的异步任务、事件存活、重试及成功/失败目标，通过 `FunctionName` 附着到已有或同栈函数；不要把 API 请求体嵌套成 `AsyncConfig`。[异步调用配置](knowledge://clouds/aliyun/products/fc3/asyncinvokeconfig.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-asyncinvokeconfig)
- **`ALIYUN::FC3::ConcurrencyConfig`**：用 `ReservedConcurrency` 为函数预留账号并发额度；它不同于 Function 的单实例并发 `InstanceConcurrency`，也不负责预留实例数量。[并发额度配置](knowledge://clouds/aliyun/products/fc3/concurrencyconfig.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-concurrencyconfig)
- **`ALIYUN::FC3::ProvisionConfig`**：为函数配置预留实例以及定时、指标追踪策略，减少冷启动；`FunctionName` 与 `DefaultTarget` 必填，`Qualifier` 可选。选择前先核对账号配额，并与并发额度配置区分。[预留实例配置](knowledge://clouds/aliyun/products/fc3/provisionconfig.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc3-provisionconfig)

`ALIYUN::FC3::CustomDomain` 管理域名路由与证书（[接入与路由核对](knowledge://clouds/aliyun/products/fc3/custom-domain-access.md)）；`ALIYUN::FC3::FunctionInvoker` 部署时主动执行函数，`ALIYUN::FC3::VpcBinding` 绑定 VPC。非 Function 默认依赖，见[其他生命周期资源](knowledge://clouds/aliyun/products/fc3/fc3-function.md)。

## 旧版 FC 服务、发布与依赖

- **`ALIYUN::FC::Service`**：旧版 Function 的父级，统一承载授权、日志、VPC、NAS 等共享配置；复用已有服务时传服务名，同栈管理时才声明 Service。[服务与函数边界](knowledge://clouds/aliyun/products/fc3/fc2-service-release.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-service#concept-186414)
- **`ALIYUN::FC::Function`**：在旧版服务下创建函数，`ServiceName`、`FunctionName`、`Runtime`、`Handler` 必填；服务须已存在或同栈创建，不能将其写成 FC3 的独立函数。[服务与函数边界](knowledge://clouds/aliyun/products/fc3/fc2-service-release.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-function)
- **`ALIYUN::FC::Version`**：为旧版服务发布版本，`ServiceName` 必填且长度 1~128；`VersionId` 输出可供别名引用。它与 FC3 的 FunctionVersion 不可互换。[发布服务版本](knowledge://clouds/aliyun/products/fc3/fc2-service-release.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-version#concept-2454758)
- **`ALIYUN::FC::Alias`**：为旧版服务提供稳定别名，`AliasName`、`ServiceName` 必填，`VersionId` 可选、指向已发布主版本；切换前确认目标 Alias 已由当前栈管理且新旧版本齐备，仅修改 `VersionId` 并保持其余属性不变。前置依赖与触发器衔接见[别名最小切换](knowledge://clouds/aliyun/products/fc3/alias-version-rollout.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-alias#concept-2454767)
- **`ALIYUN::FC::ProvisionConfig`**：为旧版服务下的函数别名配置固定预留实例，`ServiceName`、`FunctionName`、`Qualifier`、`Target` 均必填；目标服务、函数与别名须存在，不能套用 FC3 字段。[旧版预留配置](knowledge://clouds/aliyun/products/fc3/provisionconfig.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-provisionconfig#concept-2487597)
- **`ALIYUN::FC::Layer`**：创建旧版层以复用公共依赖、运行时或工具库，独立声明且不要求随层创建 Service；`Code`、`CompatibleRuntime`、`LayerName` 的组合约束与 FC3 LayerVersion 不同。[层与依赖复用](knowledge://clouds/aliyun/products/fc3/fc-layer.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-layer#concept-c972875)
- **`ALIYUN::FC::CustomDomain`**：旧版域名入口，路由到既有函数或别名；目标须已存在或同栈先建，不改别名指向。[接入与路由核对](knowledge://clouds/aliyun/products/fc3/custom-domain-access.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-customdomain#concept-xsc-jmm-4fb)
- **`ALIYUN::FC::Trigger`**：旧版函数的事件入口，`ServiceName`、`FunctionName` 定位函数，`Qualifier` 可选、默认 `LATEST`；指向别名时切换主版本无须改触发器。[触发器衔接](knowledge://clouds/aliyun/products/fc3/alias-version-rollout.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-fc-trigger)

## 只读数据源查询

- **`DATASOURCE::FC::Aliases`**：按 `ServiceName` 只读查询旧版服务下已有别名，返回 `AliasNames` 或 `Aliases`，不创建或修改别名。[别名查询与排错](knowledge://clouds/aliyun/products/fc3/datasource-fc-aliases.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-aliases#concept-2c05bf4)
- **`DATASOURCE::FC::Functions`**：按 `ServiceName` 只读查询旧版 FC 2.0 服务下函数列表，返回 `FunctionNames` 或 `Functions`；不适用于 FC3，为查询不声明函数资源。[函数列表查询与排错](knowledge://clouds/aliyun/products/fc3/datasource-fc-functions.md) · [Schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-fc-functions#concept-5ae51ac)
