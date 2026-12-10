# ALB 同栈创建与复用

[返回主入口](knowledge://clouds/aliyun/products/slb/slb.md)

字段约束、资源依赖和易错边界见 [ALB ROS 资源参考](knowledge://clouds/aliyun/products/slb/alb-ros-reference.md)。本页只讲何时同栈创建、何时复用已有资源，以及外部 ID 的参数化方式。

## 同栈创建还是复用

- 同栈创建时，先创建 `ALIYUN::ALB::LoadBalancer` 与 `ALIYUN::ALB::ServerGroup`；`ALIYUN::ALB::Listener` 通过 `LoadBalancerId` 关联实例并把 `DefaultActions` 指向服务器组；`ALIYUN::ALB::Rule` 通过 `ListenerId` 挂到监听；`ALIYUN::ALB::BackendServerAttachment` 通过 `ServerGroupId` 绑定成员。同栈资源用 `Ref` 或 `Fn::GetAtt` 引用。
- 复用已有实例、服务器组、监听、证书、VPC、可用区或交换机时，只把对应 ID 作为参数传入，不创建同用途替代资源；需求明确要求复用时保持引用关系。
- 只需要后端逻辑组而不绑定成员时，创建 `ServerGroup` 即可；需要 ECS、ENI、ECI 或 IP 成员时才创建 `BackendServerAttachment`。
- 默认流量由 `Listener` 的 `DefaultActions` 处理；出现路径、Header、Cookie 等条件时才增加 `Rule`。

## 外部资源参数与引用

复用已有 VPC、可用区和交换机时，可按以下方式配置控制台参数关联。`AssociationProperty` 与 `AssociationPropertyMetadata` 属于 `Parameters`，用于筛选，不是 ALB 资源字段。

- `VpcId`：`AssociationProperty: ALIYUN::ECS::VPC::VPCId`，常用 Metadata 为 `RegionId: ${ALIYUN::Region}`。
- `ZoneId<N>`：`AssociationProperty: ALIYUN::ECS::ZoneId`，常用 Metadata 为 `RegionId: ${ALIYUN::Region}`。
- `VSwitchId<N>`：`AssociationProperty: ALIYUN::VPC::VSwitch::VSwitchId`，常用 Metadata 联动 `RegionId`、`VpcId` 与同编号 `ZoneId`。

同编号 Zone 与 VSwitch 成对进入同一个 `ZoneMappings` 项。证书等其他外部 ID 若未在目标参数规范核对到确切关联属性，保持必填 `String` 并在 `Certificates[].CertificateId` 用 `Ref` 引用，不要为满足泛化规则臆造属性名。真实云 ID 不写成常量。参见 [ROS 参数动态选择](https://help.aliyun.com/zh/ros/use-cases/select-parameter-configurations-in-the-ros-console) 与 [VPC AssociationProperty](https://help.aliyun.com/zh/ros/vpc-resources)。

## 可用区查询与健康检查模板复用

- 需要预查地域可用区时使用 `DATASOURCE::ALB::Zones`；`RefreshOptions` 常见取值为 `Always` 或 `Never`，输出 `ZoneIds` 与 `Zones`。数据源只提供查询结果，不创建交换机，也不证明账号配额、交换机可用或部署成功（[数据源 schema](https://help.aliyun.com/zh/ros/developer-reference/datasource-alb-zones)）。
- 需要沉淀可复用健康检查参数时创建 `ALIYUN::ALB::HealthCheckTemplate` 并输出 `HealthCheckTemplateId`；后续流程按官方资源关系引用。应用到已有服务器组前，先核对目标版本 schema 或相应 API（[模板 schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-alb-healthchecktemplate#concept-ae1dcb3)）。
- 同栈创建网络资源时用 `Ref` / `Fn::GetAtt` 引用；复用已有网络时用参数传入 ID，并检查每个 `ZoneMappings` 项的成对关系。

## 查证与不确定边界

- 已有摘录与目标环境 schema 冲突时，以目标环境 schema 为准；无法核对时保留适用条件并注明不确定，不把字段推断为不存在或产品不支持。
- 模板配置不证明库存、权限、配额、证书可用性或部署验收已通过。
