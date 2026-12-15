# 存储空间访问地址与刷新策略的下游绑定条件

返回 [OSS 产品指南](knowledge://clouds/aliyun/products/oss/oss.md)。

## 何时采用

同栈新建 Bucket（`ALIYUN::OSS::Bucket`）或用 `DATASOURCE::OSS::Bucket` 按名称查询既有存储空间后，要把访问地址写入同地域 ECS 应用、公网客户端或其他下游配置时使用本专题。先确定三件事：访问主体从哪个网络访问、地址来自新建还是查询来源、栈更新时是否要重读既有桶信息。应用身份、凭证与对象路径映射见 [应用接入 OSS](knowledge://clouds/aliyun/products/oss/application-integration.md)；本页只处理地址绑定，不接管既有 Bucket 的生命周期或配置。

OSS 访问不同地域需要不同的访问域名（Endpoint）。不要把某个地域曾用过的地址复制到另一个地域的 Bucket，也不要把 `Location` 当作访问地址；它用于核对 Bucket 所在数据中心或地域信息。[什么是对象存储 OSS](https://help.aliyun.com/zh/oss/user-guide/what-is-oss)

## 访问主体与地址来源绑定

两类来源的返回属性名不同：新建来源返回 `DomainName`、`InternalDomainName` 等域名属性，查询来源返回 `ExtranetEndpoint`、`IntranetEndpoint` 等端点属性。先按来源核对支持的字段，再按下表绑定，不要把另一来源的属性名直接套用：

| 访问主体 | 地址来源 | 新建来源输出 | 查询来源输出 | 查询来源刷新取值 |
|---|---|---|---|---|
| 同地域 ECS 应用 | 内网访问地址 | `InternalDomainName` | `IntranetEndpoint` | 按是否要求栈更新时重读取 `Always`；否则默认 `Never` |
| 公网客户端、跨地域访问 | 外网访问地址 | `DomainName` | `ExtranetEndpoint` | 同上 |
| 下游还需要桶名 | Bucket 名称 | `Name` | `Name` | 同上 |

- 桶名、地域与访问地址是不同信息，分别读取对应输出，不要互相顶替，也不要因桶名相同或复制其他模板配置就把另一地域的地址写入下游。查询来源按必填 `BucketName` 绑定要查询的既有桶，绑定错误会把下游配置指向另一个桶。
- `IntranetEndpoint` 的官方含义是供同一地域 ECS 实例访问 Bucket 的内部端点；不要把它推广为所有私网主体都可用的地址，其他计算产品或私网链路先查对应 Endpoint 官方说明再绑定。[DATASOURCE::OSS::Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket)
- 内网访问地址适用于同地域阿里云内网环境；官方说明内网访问可避免外网流量费用，并获得更稳定的连接与更低的访问延迟。公网客户端不在该范围内，使用外网访问地址，按外网流量计费。[通过 Endpoint 和 Bucket 域名访问 OSS](https://help.aliyun.com/zh/oss/user-guide/access-oss-via-bucket-domain-name)
- 下游需要名称或地址时，读取所选资源的实际返回属性（例如通过 `Fn::GetAtt` 取 `Name`、`IntranetEndpoint`、`InternalDomainName` 等），不要把资源逻辑 ID 自身或 `Location` 当作返回值；各来源支持的属性以对应资源 schema 为准。[DATASOURCE schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket) · [Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket)
- 同栈新建时，下游通过资源返回属性取得名称和地址，并依赖 Bucket 就绪后再完成应用配置；查询既有 Bucket 时，下游依赖数据源完成查询。仅把地址放在栈 Outputs 不表示应用已经使用它。
- 同栈新建的 Bucket 已返回名称与域名，优先直接引用该资源输出；除非另有独立查询需求，不为读取刚创建的桶再添加 `DATASOURCE::OSS::Bucket`。

## 查询结果刷新策略

`DATASOURCE::OSS::Bucket` 的 `RefreshOptions` 控制资源栈更新时是否刷新数据源，有效值为 `Always` 与 `Never`：

- `Never` 是默认值：更新堆栈时从不刷新数据源资源。下游绑定只需首次查询读取即可满足时保持默认，不要默认期待查询结果会随每次栈更新自动重读。
- `Always`：更新堆栈时始终刷新数据源资源。要求栈更新时重读既有桶信息（如端点、地域等以最新查询结果为准）时显式设置。

该开关只属于只读查询来源；`ALIYUN::OSS::Bucket` 的返回值随资源创建与更新由 ROS 管理，没有对应的数据源刷新属性。只读查询不接管 Bucket 配置，也不会隐式修改 ECS 或客户端配置；下游是否真正使用查询结果，取决于模板把对应返回属性写入哪个应用配置、命令或输出。[DATASOURCE::OSS::Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket)

## 下游绑定与变更前核对

- 下游引用逐项核对 `Fn::GetAtt` 的资源逻辑 ID 与属性名：内网、外网、桶名分别绑定对应字段，避免把公网客户端配置到内网地址，或让本可走内网的同地域 ECS 统一走公网域名。
- 执行栈更新前在变更预览中按“访问主体—Bucket 来源—输出字段—刷新取值—下游引用”逐项回读：同地域 ECS 是否取内网地址，公网或跨地域客户端是否取外网地址，新建与查询来源是否使用了各自支持的返回属性，`RefreshOptions` 调整带来的重读行为是否符合预期，变更范围只覆盖预期内的配置写入。
- 查询既有 Bucket 时核对 `BucketName` 指向实际业务桶；下游读取的数据源与输出字段应和该桶一致，不要把名称相近、用途不同或另一地域桶的地址交叉引用。
- 改变访问主体或 Bucket 来源时，同步更新下游配置和依赖；变更预览确认后再执行，并用代表性访问主体验证实际读写路径。

## 易错边界

- 字段名混用：把另一来源的属性名直接套用会导致引用失败；引用报错或取空时，先按资源类型与资源 schema 核对该类型支持的属性名。
- 内网地址只适用于同地域阿里云内网环境；公网客户端误用内网地址会无法访问。
- 默认 `RefreshOptions` 为 `Never`；把“查询过一次”理解为“每次栈更新都会重读”，会让下游继续使用旧值。
- 域名构成、SDK 配置方式、传输加速与自定义域名等特殊域名类型见官方文档；本页只保留常规内外网选择与刷新决策。

[通过 Endpoint 和 Bucket 域名访问 OSS](https://help.aliyun.com/zh/oss/user-guide/access-oss-via-bucket-domain-name) · [DATASOURCE::OSS::Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-oss-bucket) · [ALIYUN::OSS::Bucket schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-oss-bucket) · [什么是对象存储 OSS](https://help.aliyun.com/zh/oss/user-guide/what-is-oss)
