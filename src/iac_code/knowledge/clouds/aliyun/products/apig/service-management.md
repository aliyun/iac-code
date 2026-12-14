# 接入与查询后端服务

返回[云原生API网关（APIG）产品入口](knowledge://clouds/aliyun/products/apig/apig.md)。

## 创建还是查询

- 需要在指定网关下新增服务时使用 `ALIYUN::APIG::Service`，其 `Properties.GatewayId` 必填；只需要已有服务的 `GatewayId`、地址或来源等详情时，使用 `DATASOURCE::APIG::Service`，不要为了查询再创建一个服务。
- 查询栈外已有服务时，将已有 ID 传给数据源的必填 `Properties.ServiceId`，模板不必额外声明网关或创建型服务。数据源只读，不代表权限或运行时健康已验证。数据源的输入面只有必填 `ServiceId`（String）与可选 `RefreshOptions`（刷新策略见下文），`GatewayId`、`SourceType` 等创建型输入不属于数据源。`ServiceId` 常见做法是由 String 参数经 `Ref` 提供；产品本身不要求为该查询参数附加任何元数据，描述、关联属性等字段只在调用方明确指定时写入。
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

`DATASOURCE::APIG::Service.Properties.RefreshOptions` 非必填，控制资源栈更新时数据源的刷新时机，有效值 `Never`、`Always`：默认 `Never`，更新资源栈时从不刷新数据源；设为 `Always` 则每次更新资源栈都重新查询。两种取值的触发点都是栈更新这一动作，服务端变更本身不会触发刷新。官方将 `RefreshOptions` 标记为允许更新，可在已有数据源上直接调整策略，无需重建资源。见[数据源官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service)。

按结果用途选择刷新策略：

- 保持默认 `Never`：查询结果只用作稳定的接线信息（如取 `GatewayId`、`ServiceId` 供下游引用），或服务详情稳定、后续栈更新不依赖服务详情变化时，不必每次更新都重新查询。
- 显式设 `Always`：查询栈外已有服务，且路由指向、迁移切换等决策依赖 `Addresses`、`GroupName`、`SourceType` 等可能随服务端变化的详情，需要每次栈更新都取最新值时。

### 栈更新后查询详情滞后

用数据源查询栈外服务时，服务端地址或分组变更后仅更新资源栈，若沿用默认 `Never`，`Addresses`、`GroupName` 等详情输出仍是上次查询的快照；把栈输出里的旧地址当作最新详情，会做错路由指向或迁移切换决策。刷新以整个数据源资源为单位，全部输出共享同一次查询快照，不存在只有个别字段变新的情况。发现输出滞后时按以下顺序定位：

1. 先核对数据源的 `RefreshOptions`：未设置即默认 `Never`，栈更新不会刷新，这是输出滞后的首要原因，不要先怀疑服务端。
2. 确认变更之后是否真的执行过栈更新：`Always` 只在栈更新时刷新，即使已设 `Always`，变更后没有栈更新动作，输出同样停留在旧值。
3. 核对 `Properties.ServiceId` 是否指向目标服务，排除查错对象。
4. 以上都排除后，再通过控制台或 API 核对服务端实际详情是否已变更生效。数据源输出只是查询快照，不据此推断健康检查或连通性结论。

确认滞后由默认 `Never` 引起、且路由或切换决策需要最新详情时，把该数据源的 `RefreshOptions` 改为 `Always`，再执行一次栈更新即可重新查询；只在服务端做变更不会触发刷新。

两种类型的返回清单应分别核对。`ALIYUN::APIG::Service` 可读取 `ServiceId`、`GatewayId`、`ServiceName`、`Addresses` 等，但其已文档化输出不含 `SourceType`；`DATASOURCE::APIG::Service` 的 `Fn::GetAtt` 公布 `Addresses`、`GroupName`、`SourceType` 等详情。需要明确读取服务来源时选择数据源，不把数据源的输出属性套到创建型服务，也不要把 `RefreshOptions` 写给创建型服务。完整输出以各自官方定义和目标 schema 为准。

## 核对调用方绑定与引用目标

调用方以“某标识对应 APIG 的 Service”这类表述指定资源时，该标识就是模板中的资源逻辑 ID；`Service` 只是 ROS 类型短名，不是默认逻辑 ID。二者不一致时，一处误判会连带三类错误：参数名拼错、`Ref` 指向未声明的参数、`Fn::GetAtt` 首个操作数仍写类型短名。出现输入参数或输出引用问题时，按以下顺序逐项核对：

1. 调用方明确指定的逻辑 ID、参数名和输出名以指定值为准，不沿用样例中的逻辑 ID，也不用类型短名替代。
2. 其余参数按调用方给定的命名规则，用该逻辑 ID 拼接属性原名（如与 `ServiceId` 拼接），并确认 `Properties.ServiceId` 的 `Ref` 目标与参数声明逐字一致。
3. 输出或下游资源读取数据源详情（如 `GatewayId`）时，`Fn::GetAtt` 首个操作数必须是本模板实际声明的该逻辑 ID，属性属于数据源公布清单；不要用对数据源自身的 `Ref` 替代返回值。
4. 确认没有把创建型 `ALIYUN::APIG::Service` 的输入（如 `GatewayId`、`SourceType`）误写给数据源，或误用另一资源的输入；两类返回清单的边界见上节。[数据源官方定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-apig-service)
