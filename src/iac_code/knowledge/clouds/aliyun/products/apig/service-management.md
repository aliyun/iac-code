# 接入与查询后端服务

返回[云原生API网关（APIG）产品入口](knowledge://clouds/aliyun/products/apig/apig.md)。

## 创建还是查询

- 需要在指定网关下新增服务时使用 `ALIYUN::APIG::Service`，其 `Properties.GatewayId` 必填；只需要已有服务的 `GatewayId`、地址或来源等详情时，使用 `DATASOURCE::APIG::Service`，不要为了查询再创建一个服务。
- 查询栈外已有服务时，将已有 ID 传给数据源的必填 `Properties.ServiceId`，模板不必额外声明网关或创建型服务。数据源只读，不代表权限或运行时健康已验证。
- 同栈新建服务后，如果只需输出 `ServiceId` 等服务资源本身支持的属性，可直接读取服务资源；需要数据源公布的 `SourceType` 输出或明确执行详情查询时，再增加数据源。[Service 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service)、[数据源官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service)

复用已有网关时，可由 String 参数提供网关 ID，再通过 `Ref` 写入创建型服务的 `Properties.GatewayId`。同栈创建网关时，可读取 `ALIYUN::APIG::Gateway` 的 `GatewayId` 输出。同栈查询新服务时，将数据源的 `Properties.ServiceId` 设为对服务资源 `ServiceId` 输出的 `Fn::GetAtt`，引用会建立查询对创建的隐式依赖；只有其他顺序无法由引用表达时，再使用 `DependsOn`。

`ServiceId` 不应写入 `ALIYUN::APIG::Service.Properties`：它是该资源的输出，却是数据源的必填输入。字段同名不表示两种类型可以互换。

## 按来源补齐条件

`Properties.SourceType` 是服务来源的选择入口。官方 schema 摘要列出的常见来源包括 `DNS`、`K8S`、`MSE_NACOS`、`FC3`、`SAE_K8S_SERVICE`、`VIP`、`AI`、`AGENT`；完整、当前的 `AllowedValues` 以[Service 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service)或目标 `GetResourceType` schema 为准，不把示例当成永久白名单。任务明确限定来源时，模板参数的 `AllowedValues` 只保留指定子集即可。

以下条件会改变配置是否完整：

- `ServiceName` 虽在属性表中标记可选，但 `SourceType` 为 `VIP`、`DNS` 或 `AI` 时必须手动填写。
- `SourceType=MSE_NACOS` 时，`GroupName` 必填。
- `SourceType` 为 `K8S` 或 `MSE_NACOS` 时需要指定 `Namespace`；在 `K8S` 下它表示 Kubernetes 服务命名空间。不同来源的语义不得相互照搬。
- `AiServiceConfig` 用于 `SourceType=AI` 的 AI 服务配置；是否显式填写及其嵌套结构按当前 schema 核对，不凭属性名补空 map。
- 使用固定地址时，`Addresses` 是 IP 或域名字符串列表，最多 10 组；不要为填满可选属性而添加空地址或无意义默认值。通过单个参数传完整列表时，常见做法是使用 Json 参数并整体 `Ref`；`NoEcho` 只按参数可见性需求设置，不是 APIG 的地址约束。[ROS 参数规范](https://help.aliyun.com/zh/ros/user-guide/overview-10)
- `Qualifier` 表示函数版本或别名；涉及具体来源类型时先核对其适用条件，不把函数字段泛化到其他来源。

只填写任务需要、必填或由来源条件触发的属性。完整字段、嵌套结构及资源组等可选配置见[Service 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-apig-service)。

## 查询刷新与结果引用

`DATASOURCE::APIG::Service.Properties.RefreshOptions` 为可选刷新策略，官方摘要列出 `Always`、`Never`；其中 `Never` 表示栈更新时不刷新数据源。`Always` 的完整刷新时机及未设置时的默认行为若影响结果，应查[数据源官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service)或当前 schema，不推断默认值。

两种类型的返回清单应分别核对。`ALIYUN::APIG::Service` 可读取 `ServiceId`、`GatewayId`、`ServiceName`、`Addresses` 等，但其已文档化输出不含 `SourceType`；`DATASOURCE::APIG::Service` 额外公布 `SourceType`。需要明确读取服务来源时选择数据源，不把数据源的输出属性套到创建型服务，也不要把 `RefreshOptions` 写给创建型服务。完整输出以各自官方定义和目标 schema 为准。
