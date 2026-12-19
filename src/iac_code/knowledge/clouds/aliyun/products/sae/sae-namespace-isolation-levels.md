# 按隔离需求选择 SAE 命名空间隔离层级

本专题属于 [SAE 产品入口](knowledge://clouds/aliyun/products/sae/sae.md)，与[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)、[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)互为补充：本页先决定隔离层级与命名空间/VPC 组合；属性写法、只读查询与输出引用见对应专题。

## 何时采用

在同一地域用 ROS 为多套运行环境（如开发、测试、生产）做隔离规划，需要在沿用所在地域默认命名空间、同一 VPC 下新建多个自定义命名空间、各环境分用不同 VPC、跨地域分别部署之间选择。动手前先确认隔离需求落在哪一层——无需按环境区分、仅需逻辑隔离、需要网络层隔离还是需要地域级隔离——再决定命名空间与 VPC 的组合。

## 官方界定的隔离边界

- 命名空间是 SAE 的**逻辑隔离运行环境**，从**服务调用与分布式配置推送**的视角隔离开发、测试、生产等环境（[基本概念](https://help.aliyun.com/zh/sae/product-overview/terms)、[什么是 Serverless 应用引擎](https://help.aliyun.com/zh/sae/product-overview/what-is-serverless-app-engine)）。该结论只覆盖这两个视角，**不是网络隔离边界**，不能把“已划分命名空间”当作“网络已隔离”。
- 每个地域自带一个默认命名空间，无需手动创建；默认命名空间不满足业务隔离需求时才新建自定义命名空间（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。
- 网络归属按 VPC 计算：一个命名空间只能关联一个 VPC，一个 VPC 可被多个命名空间关联；控制台创建命名空间须选择 VPC，切换关联 VPC 前须先删除当前 VPC 内所有应用（[管理命名空间](https://help.aliyun.com/zh/sae/manage-namespaces-2-0)）。
- [ALIYUN::SAE::Namespace 资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sae-namespace#concept-2547422)的属性只有 `NamespaceId`、`NamespaceName`、`NamespaceDescription`，没有 VPC 绑定属性；`NamespaceId` 取值形如 `RegionId:LogicalId`（常见示例 `cn-hangzhou:test`）且不允许更新，标识须在设计期定好。

## 隔离需求到组合的映射

| 隔离需求 | 组合方案 | 判定要点 |
| --- | --- | --- |
| 无需按环境区分 | 沿用所在地域默认命名空间，不建创建资源；需要读取信息时用 `DATASOURCE::SAE::Namespace` | 默认命名空间由每个地域自带；只读查询不把已有命名空间纳入栈生命周期 |
| 只需在服务调用与配置推送层面区分环境 | 在同一 VPC 下为各环境新建多个自定义命名空间 | 命名空间之间逻辑隔离；网络归属仍按同一 VPC 计算，不会因多建命名空间而隔离 |
| 需要网络层隔离 | 每个环境分用 VPC，并为各环境的命名空间分别完成 VPC 关联 | 只增加命名空间而共用同一 VPC，不能满足网络隔离；VPC 内更细粒度网络控制另行按网络文档规划 |
| 需要地域级隔离或多地域部署 | 在各目标地域分别部署资源栈并规划命名空间 | ROS 地域由资源栈决定；使用完整 `RegionId:LogicalId` 格式时前缀与栈所在地域一致，使用短格式（`GetResourceType` 摘要列出）时不携带前缀，归属仍由栈所在地域决定；每个地域的默认命名空间也彼此独立 |

判断顺序：先确认是否需要按环境区分；再确认隔离是否必须落在网络层；最后确认是否跨地域。只要网络层隔离是硬性要求，就必须调整 VPC 组合，不能只增加命名空间。隔离划分只回答「怎么隔」，不改变实例保有与闲置成本；多环境规划中把测试环境闲置成本分开治理的顺序与边界见[SAE 开发测试多环境规划：隔离与成本分开决策](knowledge://clouds/aliyun/products/sae/sae-namespace-isolation-and-cost.md)。

## ROS 侧落地位置

- **默认命名空间**：不需要 `ALIYUN::SAE::Namespace`；模板只读信息时用 `DATASOURCE::SAE::Namespace`，查询定位与输出边界见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)。
- **同地域多环境新建**：每个需要栈管理的环境声明一个 `ALIYUN::SAE::Namespace`，`NamespaceId` 各不相同；`LogicalId` 按官方约束采用小写英文字母或数字，可用 `Fn::Sub` 结合 `ALIYUN::Region` 生成与栈地域一致的前缀。写法、更新行为与输出边界见[创建 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-create.md)。
- **VPC 关联**：不在 `ALIYUN::SAE::Namespace` 的模板属性内；为不同环境绑定不同 VPC 时，关联操作在控制台或对应 API 完成，先经 `GetResourceType` 核实资源定义是否已扩展，不要在模板中臆造 `VpcId` 字段。绑定结果用 `DATASOURCE::SAE::Namespace` 的 `VpcId`、`VSwitchId`、`SecurityGroupId` 输出核对（[数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-sae-namespace)）；栈更新时需要重新读取网络详情，显式设置 `RefreshOptions` 为 `Always`（见[复用与查询已有 SAE 命名空间](knowledge://clouds/aliyun/products/sae/sae-namespace-reuse.md)）。
- **跨地域**：ROS 中地域由部署资源栈所在地域决定，不在命名空间属性中指定；跨地域规划时为每个目标地域分别建栈，栈内默认或自定义命名空间的选择均按该地域规划；使用完整 `NamespaceId` 时其前缀按该地域规划，`GetResourceType` 摘要还列出不带前缀的短格式，归属可用数据源输出 `BelongRegion` 核对。
- **改变组合的影响**：从共用 VPC 改为独立 VPC 涉及切换命名空间关联的 VPC。官方支持创建后切换，但切换前须先删除当前 VPC 内全部应用，因此不要把切换当作无损模板更新。承载应用的环境先用数据源输出 `AppCount`、`VpcId`、`VSwitchId` 核对存量应用与网络，替换与保护决策见[存量 SAE 命名空间迁入栈管理与既有资源保护](knowledge://clouds/aliyun/products/sae/sae-namespace-import-and-protection.md)。

## 易错边界

- **把命名空间当网络隔离边界**：为需要网络层隔离的环境只划分命名空间却共用同一 VPC——服务调用与配置推送被隔离，网络层未被隔离。
- 把同一 VPC 的多个命名空间当成多个网络：一个 VPC 可被多个命名空间关联，网络归属仍按 VPC 计算。
- 在 `ALIYUN::SAE::Namespace` 模板里写 `VpcId` 等网络绑定字段：官方资源定义没有该属性，网络关联需在模板外处理。
- 期望一个资源栈覆盖多个地域，或把默认命名空间当成跨地域共享环境：命名空间归属地域，跨地域按资源栈所在地域分别规划标识。
- 切换命名空间关联的 VPC 前未处理存量应用：官方要求先删除当前 VPC 内全部应用；承载应用的环境先核对 `AppCount`。
- 把逻辑隔离外推为网络、安全组或跨地域隔离：官方说明限定在服务调用与分布式配置推送视角，未承诺其他隔离能力。
- 对创建资源使用 `VpcId`、`AppCount` 等数据源输出名做 `Fn::GetAtt`：创建资源仅输出 `NamespaceId`，详情走数据源输出。
