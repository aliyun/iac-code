# 私网连接 PrivateLink

私网连接（PrivateLink）在阿里云 VPC（以及经打通的本地数据中心）与部署在其他 VPC 中的服务之间建立安全稳定的私网连接，避免公网访问风险并简化网络架构（[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)、[产品文档](https://help.aliyun.com/zh/privatelink/)）。

## 场景分流与查询顺序

先区分**接入身份**与**后端拓扑**，再决定提供方是否变更资源；不要按使用方账号数量复制服务或挂载：

- **访问已集成私网连接的阿里云服务**：阿里云充当提供方，使用方创建 `ALIYUN::PrivateLink::VpcEndpoint` 并用 `ServiceName` 指定阿里云服务名称；不自建终端节点服务，也不挂载负载均衡后端。可接入服务以官方[集成私网连接的阿里云服务](https://help.aliyun.com/zh/privatelink/aliyun-services-that-integrate-with-privatelink)清单核对。
- **首次共享自建服务**：提供方创建终端节点服务并挂载 NLB、CLB 或 ALB 服务资源，配置账号白名单；使用方在自己的 VPC 创建接口终端节点，请求经 PrivateLink 转发到该服务（[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)）。
- **已有服务仅新增使用方**：提供方已有终端节点服务并已挂载负载均衡后端；新增跨账号使用方或新的 VPC 要访问同一已发布服务，且后端与可用区不变时，复用该服务；提供方维护白名单并完成连接审批，使用方创建接口终端节点指向同一服务，不重复追加同一后端，也不为每个使用方另建服务。
- **确需新增或替换服务资源**：出现新的后端实例、后端类型或可用区时，才向已存在服务声明挂载资源；同一 `ServiceId` 下的同一 `ResourceId` 不要重复挂载。

查询与修正顺序：先确认变更对象是使用方还是后端，再核对既有服务的资源列表、白名单与可用区；出现重复挂载、绑定或不可更新字段错误时，先修正声明或授权，不要原样重试，也不要用另建服务绕过。分流、字段绑定与挂载细节见[为已有服务挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。

## 资源选型

三个 ROS 资源分提供方与使用方两侧，可独立声明，也可同栈组合；按目标资源读对应专题，跨侧组合时再读相邻专题。PrivateLink 通常复用双方已有的 VPC、交换机、安全组与负载均衡实例；栈内只新建终端节点服务、终端节点或挂载关系对象。

### ALIYUN::PrivateLink::VpcEndpointService（提供方发布服务）

把已有负载均衡背后的服务发布为终端节点服务，并管理账号白名单（`User`）、连接审批（`AutoAcceptEnabled`）、连接带宽与付费方。依赖同地域 VPC 内支持 PrivateLink 的服务资源：官方共享流程支持公网/私网 NLB、ALB 实例与按量付费的私网 CLB 实例（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）。首次发布服务，或新建服务并一次性声明后端时选它；已有服务仅新增使用方时更新白名单，不另建服务。只用于**共享自建服务**；目标是访问已集成私网连接的阿里云服务时不选它。服务资源绑定、授权审批、带宽付费与高可用决策见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)。

### ALIYUN::PrivateLink::VpcEndpointServiceAttachment（向已有服务追加后端）

在共享自建服务场景下，向**已存在**的终端节点服务追加单个服务资源，适合跨栈复用已有服务、后端独立生命周期或按可用区增量补充。仅提供方确需新增、替换服务资源或补充可用区时使用；仅新增使用方时不使用。已有服务增删后端用本资源；新建服务一次性声明后端用 `VpcEndpointService` 的 `Resource` 对象列表；不要对同一后端重复挂载。`ServiceId`、`ResourceId`、`ResourceType` 为创建时必填且不允许更新，`ZoneId` 是否必填随后端类型变化；改动只能按替换挂载处理。必填项、绑定语义、可用区决策、替换影响与返回值见[为已有服务挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment#concept-a7b66f1)。

### ALIYUN::PrivateLink::VpcEndpoint（使用方接入服务）

在使用方 VPC 中创建终端节点，接入其他 VPC 共享的自建服务或已集成私网连接的阿里云服务；系统在所选交换机生成 ENI，流量受消费侧安全组控制。`VpcId` 必填；接入目标在 `ServiceId` 与 `ServiceName` 中恰好填写其一，且均不允许更新；依赖消费侧交换机与安全组，接入共享自建服务时还依赖提供方授权与审批；接入阿里云服务时用 `ServiceName` 指定服务名称、由阿里云充当提供方。终端节点形态、网络配置、命名约束与排查顺序见[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。

## 关键约束与操作判断

- **可用区交集**：同地域接入时，终端节点可用区必须在终端节点服务提供服务的可用区（与服务资源所属可用区一致）中选择；先确认服务资源实际可用区，再选消费侧交换机（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）。跨地域方案与地域支持范围按官方文档核对，不在本页推断。
- **复用还是同栈新建**：已有 VPC、交换机、安全组、负载均衡实例及跨账号/跨栈服务 ID 或名称用 `Parameters` 传入，不重复新建、不硬编码实例 ID；只有用户要求新建的对象写入 `Resources`。同栈先建服务再接入时，用 `Fn::GetAtt` 读取提供方 `ServiceId` 或 `ServiceName`；跨栈经 `Outputs` 输出后由对方参数承接。
- **授权与连通性**：提供方先把使用方账号加入服务白名单，连接经自动或人工审批接受后才可用；授权状态与连接健康不能只从模板推断，由部署方在控制台或 API 核实。
- **字段形态以官方 Schema 为准**：ROS 属性与 OpenAPI 参数形态不同，列表/对象嵌套、字段单复数与枚举大小写不得凭记忆推断；未确认字段先核对目标资源的官方 ROS 定义。

账号权限、地域与可用区支持、实例库存、交换机 IP 余量与实际连通性由部署方另行核对。
