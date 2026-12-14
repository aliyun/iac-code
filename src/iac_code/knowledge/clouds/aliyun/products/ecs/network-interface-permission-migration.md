# 弹性网卡授权迁移

相关入口：[ECS 产品指南](knowledge://clouds/aliyun/products/ecs/ecs.md)。

## 何时采用

`ALIYUN::ECS::NetworkInterfacePermission` 用于把本账号已有的弹性网卡授权给其他账号，适合跨账号共享网卡并把这笔授权纳入 ROS 模板统一管理的场景。它只声明授权关系，不创建弹性网卡；`NetworkInterfaceId` 必须来自既有记录或可解析的同栈网卡输出。需要核对既有授权时使用查询接口，不要为了查询而在模板中新增授权资源。

## 授权输入与输出

- `NetworkInterfaceId`：被授权的弹性网卡 ID。该资源不创建网卡，网卡需先存在或在同一方案中另行创建后引用。
- `AccountId`：接收授权的目标账号 ID。官方资源摘要说明可为云伙伴（认证 ISV）或个人用户。
- `Permission`：授权动作。官方 ROS 资源目录摘要将 `InstanceAttach` 标为当前唯一支持值，表示允许目标账号把该网卡挂载到其 ECS 实例；实例与弹性网卡须在同一可用区。完整取值和挂载语义以[资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ecs-networkinterfacepermission)与 [CreateNetworkInterfacePermission](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-createnetworkinterfacepermission)为准。
- 三项输入分别对应网卡 ID、目标账号 ID 和授权动作，不要用其他资源的输入或输出替代。ROS 资源定义将三项均标为 String、必填且不允许更新；Create API 中 `AccountId` 为 integer 属接口差异，ROS 模板以资源定义为准。
- `Fn::GetAtt` 可返回 `NetworkInterfacePermissionId`。输出授权结果时引用该返回属性，不要把输入参数或类型名当作授权 ID。资源声明表达“新建一笔授权”，不是只读查询，也不是导入任意既有记录；当前资源定义未提供以既有授权 ID 作为输入的属性。

## 迁移前核对与防重复

1. 迁移前先在目标地域调用 [DescribeNetworkInterfacePermissions](https://help.aliyun.com/zh/ecs/developer-reference/api-ecs-2014-05-26-describenetworkinterfacepermissions)，可按弹性网卡 ID 等条件查询已有授权，并翻页核对，避免只看第一页。
2. 用返回的 `NetworkInterfaceId`、`AccountId`、`Permission` 与拟声明值逐项比对，并记录 `NetworkInterfacePermissionId`；`PermissionState` 可作为核对信息，但不能据此推断授权会自动生效、失效或被更新。
3. 若同一网卡已存在相同账号与授权项，不要再为同一组取值声明新的 `ALIYUN::ECS::NetworkInterfacePermission`。官方创建接口错误表中的 `InvalidOperation.PermissionExisted` 表示该网卡授权已存在，可作为重复创建风险的核对信号；此时保留原有管理方式，或先确认官方支持且计划采用的纳管方式。
4. 若不存在相同授权，才在模板中新增授权声明，并输出 `NetworkInterfacePermissionId`。资源与输出若受条件控制，应使用同一业务条件，避免“资源未创建但输出被启用”或相反的不一致。
5. 部署中断、超时或返回错误后，先查询授权是否已经生成，再依据错误与当前状态决定后续动作；不要在未知状态下对同一网卡重复创建。环境不同则网卡 ID、账号 ID 和授权状态都须重新核对，不能从其他环境复制结论或取值。

## 不可更新约束与变更路径

官方 ROS 资源定义将 `NetworkInterfaceId`、`AccountId`、`Permission` 均标为必填且**允许更新为否**；`Fn::GetAtt` 可返回 `NetworkInterfacePermissionId`。因此：

- 修改授权账号、目标网卡或授权动作，都不能按“原地修改属性”处理。模板更新不会把旧账号授权原地替换成新账号授权；应识别为资源级变更，先用变更集或官方资源定义确认实际变更路径，不能默认 ROS 会执行账号替换。
- 需要更换账号或网卡时，先按新的三元组核对目标网卡是否已有相同授权，再准备新的授权声明；旧授权保留、移出栈管理或撤销须走官方支持的运维路径并单独确认，不能靠改属性推断，也不要只改属性后反复重试。
- 仅需要引用既有授权 ID 时，不要为获得 `Fn::GetAtt` 输出而对同一网卡重复创建授权；先核对存量授权并保留其管理方式，直至确认可用的纳管路径。
- 若模板工具提示可原地更新而官方 schema 标记“不允许更新”，先暂停执行并核对 ROS 类型、文档版本与变更集，不能以工具提示覆盖官方约束。

## 受保护边界

- 迁移或变更评审只把授权声明、授权 ID 输出及其启用条件作为本次差异；既有 `ALIYUN::ECS::Instance`、`ALIYUN::ECS::InstanceGroup`、`ALIYUN::ECS::SecurityGroupEgresses` 等在用配置属于受保护边界，除非用户明确要求变更，不应借授权迁移一并修改。
- 授权声明本身不改变实例、实例组、安全组出方向规则或网卡挂载关系；若确需变更，另立变更单并核对各自依赖。授权切换对在用网络的影响，须结合网卡与实例挂载状态评估，实际结果以 ROS 与官方执行返回为准。

本页仅覆盖模板与文档层面的判断，不推断云端实际生效结果。
