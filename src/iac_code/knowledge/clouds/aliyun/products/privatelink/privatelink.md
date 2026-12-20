# 私网连接 PrivateLink

私网连接（PrivateLink）在阿里云 VPC（以及本地数据中心）与部署在其他 VPC 中的服务之间建立安全稳定的私网连接：流量全程走私有网络，避免公网访问的安全风险并简化网络架构（[什么是私网连接](https://help.aliyun.com/zh/privatelink/what-is-a-private-network-connection)、[产品文档](https://help.aliyun.com/zh/privatelink/)）。

接入链路：服务提供方发布**终端节点服务**并挂载负载均衡服务资源；服务使用方在自己的 VPC 中创建**终端节点**，系统在所选交换机中生成弹性网卡（ENI），流量受消费侧安全组控制；连接经提供方白名单授权与审批接受后，使用方通过终端节点域名私网访问服务。端到端流程见[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)。

## 资源选型

三个 ROS 资源分提供方与使用方两侧，可独立声明，也可同栈组合。PrivateLink 通常复用双方已有的 VPC、交换机、安全组与负载均衡实例（参数传入或引用已声明资源），栈内只新建终端节点服务、终端节点或挂载关系对象。

### ALIYUN::PrivateLink::VpcEndpointService（提供方发布服务）

把已有负载均衡实例背后的服务发布为终端节点服务，并管理账号白名单（`User`）、连接审批（`AutoAcceptEnabled`）、连接带宽与付费方。依赖 VPC 内已支持 PrivateLink 的服务资源：官方同地域共享流程支持公网/私网 NLB、ALB 实例与按量付费的私网 CLB 实例（[共享您的服务](https://help.aliyun.com/zh/privatelink/share-your-service/)）。需要新建对外服务入口时选它。服务资源绑定、授权审批、带宽付费与高可用决策见[发布终端节点服务](knowledge://clouds/aliyun/products/privatelink/publish-endpoint-service.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointservice)。

### ALIYUN::PrivateLink::VpcEndpointServiceAttachment（向已有服务追加后端）

为**已存在**的终端节点服务追加单个服务资源，适合跨栈复用已有服务、后端独立生命周期或按可用区增量补充。`ServiceId`、`ResourceId`、`ResourceType` 必填且创建后不允许更新；`ZoneId` 以官方属性表为准，可选且不可更新，表示服务资源所属可用区。填写前先核对后端实例实际可用区；后续改可用区应替换挂载。是否填写、可用区交集、变更与失败后的处理见[为已有服务挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。同栈新建服务并一次性声明后端时改用 `VpcEndpointService` 的 `Resource` 列表，两条路径不要对同一后端重复挂载（[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpointserviceattachment)）。

### ALIYUN::PrivateLink::VpcEndpoint（使用方接入服务）

在使用方 VPC 中创建终端节点接入终端节点服务，ENI 落在所选交换机、流量受消费侧安全组控制。`VpcId` 必填；接入目标在 `ServiceId` 与 `ServiceName` 中恰好填写其一，且均不允许更新；依赖消费侧交换机、安全组与一个已授权、审批通过的终端节点服务。同栈创建用 `Fn::GetAtt` 引用提供方返回值，跨栈/跨账号用参数承接。网络配置、命名约束与排查顺序见[创建终端节点接入服务](knowledge://clouds/aliyun/products/privatelink/connect-endpoint.md)；[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-privatelink-vpcendpoint)。

## 关键约束与操作判断

- **可用区交集**：同地域接入时，终端节点可用区必须在终端节点服务提供服务的可用区（与服务资源所属可用区一致）中选择，否则无法建立连接；规划时先确认服务资源可用区，再选消费侧交换机（[官方说明](https://help.aliyun.com/zh/privatelink/share-your-service/)）。向已有服务追加后端时，先核对后端实际可用区，再核对消费侧可用区交集，最后按不可更新字段的替换策略处理；排查顺序见[为已有服务挂载服务资源](knowledge://clouds/aliyun/products/privatelink/attach-service-resource.md)。官方指南另设跨地域共享服务章节，跨地域方案与地域支持范围按该文档核对，不在本页推断。
- **复用已有资源还是同栈新建**：已有的 VPC、交换机、安全组、负载均衡实例及跨账号/跨栈的服务 ID 或名称用 `Parameters` 传入，不重复新建、不硬编码实例 ID；只有用户要求新建的对象写入 `Resources`。同栈先建服务再接入时，用 `Fn::GetAtt` 读取提供方 `ServiceId` 或 `ServiceName` 建立引用；跨栈经 `Outputs` 输出后由对方参数承接。
- **跨账号访问**：提供方须先把使用方账号加入服务白名单，连接经自动或人工审批接受后才可用；授权状态与连接健康不能只从模板推断，由部署方在控制台或 API 核实。
- **场景选择不是全局限制**：单账号授权、单可用区单 ENI、按名称接入等是具体场景的选择，不要反向推广成产品约束。
- **字段形态以官方 Schema 为准**：ROS 属性与 OpenAPI（如 `CreateVpcEndpointService`）参数形态不同，列表/对象嵌套、字段单复数与枚举大小写不得凭记忆推断；未确认字段先核对目标资源的官方 ROS 定义，不在本页推断。

账号权限、地域与可用区支持、实例库存、交换机 IP 余量与实际连通性由部署方另行核对，本页不宣称这些已验证。
