# 云原生API网关（APIG）

云原生API网关（APIG）集流量、微服务与安全网关于一体，是高性能、高可用的统一 API 入口，用于承接 API 接入、服务转发、流量治理与安全防护（[产品概述](https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/product-overview/what-is-cloud-native-api-gateway)）。本页是 ROS 产品入口，先给出资源选择与共性前提；字段级条件、引用写法和易错边界放在同目录业务专题。

## 资源选型

| ROS 类型 | 何时选择 | 关键前提 |
| --- | --- | --- |
| `ALIYUN::APIG::Service` | 需要在已有网关实例下新增一个后端服务，并按服务来源配置后端。 | `GatewayId` 必填且指向已有网关；`SourceType` 会改变条件字段。 |
| `DATASOURCE::APIG::Service` | 只读查询一个已有服务的详情，并把结果用于 `Outputs` 或下游引用。 | `ServiceId` 必填；不创建、不变更服务。 |
| `ALIYUN::APIG::Plugin` | 需要在已有网关实例上引用已有插件类创建插件。 | `GatewayId` 与 `PluginClassId` 必填；网关和插件类均已存在。 |

- 服务来源条件、`AiServiceConfig` 与地址数量边界见[在网关下创建服务](knowledge://clouds/aliyun/products/apig/service-creation.md)。
- 复用模板外服务与同栈“先创建后查询”的引用选择见[查询已有服务](knowledge://clouds/aliyun/products/apig/service-lookup.md)。
- 插件类选择、插件输出与未覆盖的绑定能力见[在网关上创建插件](knowledge://clouds/aliyun/products/apig/plugin-creation.md)。

## 共性决策

- 三个已核实类型都不创建网关实例。网关 ID 通常由调用方通过参数提供；不要为了让 ID 可引用而重复创建网关、插件类或已有服务。
- 新建后端服务用 `ALIYUN::APIG::Service`；复用已有服务用数据源查询。同栈需要创建后再读取详情时，把服务资源的 `ServiceId` 输出传给数据源。
- 需要读取 `SourceType` 时选择 `DATASOURCE::APIG::Service`；该属性不是服务资源的合法输出。
- 插件能力取决于所选插件类；未取得 `PluginClassId` 前，不要假设资源会自动选择默认插件类。

相关共享页：[ROS 模板实践](knowledge://clouds/aliyun/products/ros/ros-template.md)、[模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)、[阿里云产品导航](knowledge://clouds/aliyun/products/index.md)。

## 官方资料

- 产品概述：https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/product-overview/what-is-cloud-native-api-gateway
- `ALIYUN::APIG::Service`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service
- `DATASOURCE::APIG::Service`：https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service
- `ALIYUN::APIG::Plugin`：https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-plugin
