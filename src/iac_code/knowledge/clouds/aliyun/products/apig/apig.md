# 云原生API网关（APIG）

云原生API网关集流量网关、微服务网关与安全网关于一体，为业务提供高性能、高可用的统一 API 入口。ROS 可分别管理网关、后端服务、Wasm 插件类和网关插件，并用数据源查询已有服务；创建网关不会自动创建服务或插件，创建插件也不会定义插件类。产品能力见[什么是云原生API网关](https://help.aliyun.com/zh/api-gateway/cloud-native-api-gateway/product-overview/what-is-cloud-native-api-gateway)。

## 核心选型与资源依赖

### 网关与服务

- **调用方凭据**：云原生 API 网关的 API Key（API 密钥）属于消费者。在 `ALIYUN::APIG::Consumer` 的 `Properties.ApikeyIdentityConfig` 配置 API Key 身份，调用权限另行授权。仅凭“创建 API 密钥”无法确定产品，先确认调用目标，避免混用传统网关的应用密钥。
- **`ALIYUN::APIG::Gateway`：创建并管理网关实例。** 需要由当前栈管理网关生命周期时采用；新建时须提供 `GatewayName`、`PaymentType`、`Spec`、`ZoneConfig` 和 `NetworkAccessConfig`，并明确选择网络访问类型。只为已有网关添加服务或插件时，直接复用其 ID。计费、可用区、网络及日志决策见[创建与连接网关实例](knowledge://clouds/aliyun/products/apig/gateway-instance.md)和[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-gateway)。
- **`ALIYUN::APIG::Service`：在指定网关下创建后端服务。** `Properties.GatewayId` 必填；`Properties.SourceType` 决定服务来源，并影响 `ServiceName`、`GroupName`、`Namespace` 等字段是否必须填写。不能只按属性表中的“可选”标记省略来源触发的条件。接入与输出边界见[接入与查询后端服务](knowledge://clouds/aliyun/products/apig/service-management.md)和[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service)。
- **`DATASOURCE::APIG::Service`：按 `Properties.ServiceId` 只读查询一个已有服务。** 它可独立查询栈外服务，也可查询同栈新建服务，返回 `GatewayId` 等详情并公布 `SourceType` 输出；不要为了查询额外声明创建型服务。`RefreshOptions` 默认 `Never`，栈更新不刷新查询结果，路由或切换决策依赖最新地址等详情时显式设 `Always`；刷新时机、输出滞后与绑定引用排查见[接入与查询后端服务](knowledge://clouds/aliyun/products/apig/service-management.md)和[官方数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service)。

### 插件类与插件

- **`ALIYUN::APIG::PluginClass`：定义可复用的自定义 Wasm 插件类。** 需要声明新的插件名称、版本、执行方式和 Wasm 构件时采用；它不接收 `GatewayId`，也不是某个网关下的插件实例。已有插件类可直接复用其 ID。配置条件和标识获取限制见[定义插件类并创建插件](knowledge://clouds/aliyun/products/apig/plugin-management.md)和[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-pluginclass)。
- **`ALIYUN::APIG::Plugin`：基于已有插件类在指定网关下创建插件。** `Properties.GatewayId` 与 `Properties.PluginClassId` 均必填，创建后可读取 `PluginId`。插件类官方输出未公布 `PluginClassId`，不要凭资源名称拼造同栈引用。依赖和输出边界见[定义插件类并创建插件](knowledge://clouds/aliyun/products/apig/plugin-management.md)和[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-plugin)。

## 关键约束与操作判断

- **复用或同栈创建**：复用栈外网关、插件类或查询栈外服务时，由调用方提供已核验的 ID。同栈网关的 `GatewayId`、服务的 `ServiceId` 可用 `Fn::GetAtt` 传给下游资源；引用本身建立隐式依赖，只有其他顺序无法由引用表达时才额外使用 `DependsOn`。
- **区分输入和输出**：`ServiceId` 是 `ALIYUN::APIG::Service` 的输出，却是 `DATASOURCE::APIG::Service` 的必填输入；`SourceType` 是创建服务的输入，但不是该创建资源已文档化的输出，数据源输出则包含它。不要把同名输出写入 `Properties`，也不要混用各类型的返回清单。
- **按当前定义配置**：条件必填项、嵌套结构、枚举及地域能力以对应官方资源定义或 ROS `GetResourceType` 的当前 schema 为准。局部示例不能当作完整枚举、校验白名单或网络组合依据；未核实的字段不猜测。
- **保持条件一致**：仅在需要条件创建或查询时设置资源 `Condition`；引用该资源属性的输出应使用相同条件，避免条件不成立时仍读取未创建对象。

## 必要校验

生成或修改模板后，检查 JSON 可解析、ROS 类型名准确、必填及来源条件完整，且 `Ref` 目标已声明、`Fn::GetAtt` 属性属于对应资源的官方输出清单。独立模板校验按 [ROS 模板指南](knowledge://clouds/aliyun/products/ros/ros-template.md)执行；离线结构检查或 `ValidateTemplate` 通过均不代表库存、权限、网络连通、部署结果或运行时健康已验证。

参数类型与元数据见[ROS 模板参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)，其他云产品见[阿里云产品导航](knowledge://clouds/aliyun/products/index.md)。
