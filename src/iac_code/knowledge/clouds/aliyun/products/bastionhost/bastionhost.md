# 堡垒机（BastionHost）

堡垒机（BastionHost）提供集中的运维访问入口与操作审计：运维人员经堡垒机访问被纳管的资产，访问受管控、操作可审计留痕。在 ROS 中，用 `ALIYUN::BastionHost::Instance` 创建包年包月堡垒机实例，用 `ALIYUN::BastionHost::Host` 将主机纳入该实例纳管。

通用模板规则不在本页重复，见：

- 产品知识导航：[knowledge://clouds/aliyun/products/index.md](knowledge://clouds/aliyun/products/index.md)
- ROS 原生模板最佳实践（条件部署、资源引用、常用函数、Outputs）：[knowledge://clouds/aliyun/products/ros/ros-template.md](knowledge://clouds/aliyun/products/ros/ros-template.md)
- 模板参数规范（Parameters、AssociationProperty、Label、分组等）：[knowledge://clouds/aliyun/products/ros/template-parameters.md](knowledge://clouds/aliyun/products/ros/template-parameters.md)

## ALIYUN::BastionHost::Instance（堡垒机实例）

创建包年包月堡垒机实例；`StartInstanceParam` 必填，需提供交换机与安全组。输出属性 `InstanceId`（`Fn::GetAtt` 获取），同栈引用写法见[主机纳管与实例依赖](knowledge://clouds/aliyun/products/bastionhost/host-onboarding.md)。属性完整定义与可运行示例见[官方 ROS Instance 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-instance)。

选型结论（周期组合判据、版本能力对照、定案字段清单与静态校验报错情形见专题[实例选型与订阅条件](knowledge://clouds/aliyun/products/bastionhost/instance-selection.md)）：

- 订阅周期：`Period` 合法取值随 `PeriodUnit` 联动，必须按组合校验，不能按单属性枚举校验。
- 版本：仅基础运维与审计选 `Basic`；需要数据库运维管控、Linux 密码自动轮转、Web 运维、网络域代理混合运维等扩展场景，或资产规格达 1000 及以上，选 `Enterprise`。
- 定案时点：版本、启动参数（交换机/安全组）与订阅周期不允许更新，必须创建前定案；资产数与存储/带宽扩展包允许更新，可后期调整。
- 复用还是新建：已有堡垒机实例够用时不声明本资源，直接把实例 ID 交给 `Host` 纳管（见[主机纳管与实例依赖](knowledge://clouds/aliyun/products/bastionhost/host-onboarding.md)）；确需新实例时才声明 `Instance`，并在创建前定案上述不可更新字段。

## ALIYUN::BastionHost::Host（纳管主机）

在指定堡垒机实例下创建主机记录，将主机纳入纳管；输出属性 `HostId`（`Fn::GetAtt` 获取）。依赖方向 Host → Instance：`Host.Properties.InstanceId`（必填）是堡垒机实例 ID，不是 ECS 实例 ID；可引用同栈 `Instance` 的 `InstanceId` 输出，或传入已有实例 ID（可经 `DescribeInstances` 查询）。字段选择、条件必填与依赖写法见专题[主机纳管与实例依赖](knowledge://clouds/aliyun/products/bastionhost/host-onboarding.md)，属性完整定义见[官方 ROS Host 资源文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-bastionhost-host#concept-b0f2903)。
