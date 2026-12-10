# 防护策略维护

## 何时采用

- 需要把 DDoS 防护策略纳入 ROS 管理，包括策略名称、黑白名单或策略内容时，评估 `ALIYUN::DDoS::Policy`。
- 该资源不承担端口转发接入，也不在已核实字段内绑定具体高防实例。端口接入需求使用 `ALIYUN::DDoSPro::Port`，两者只在业务场景上互补。
- 如果只是提升云产品基础防御而不改网络架构，先评估 DDoS 原生防护，不要用本资源替代产品选型。

## 依赖与输入判断

- **必要输入**：`PolicyName`（String，必填）是策略名称；`Type`（String，必填）决定策略类别。常见取值示例包括 `default`、`l3`、`l4`，但本文不把它们当作完整枚举；选择前先核对[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddos-policy)。
- **黑白名单**：`BlackIpList`、`WhiteIpList` 均为可选 List，各自最多 1999 个 IP。需要拉黑或放行来源时使用对应列表，不要混用语义。
- **策略内容**：`Content` 是可选 Map，不是 IP 列表。其内部键结构未在当前资料中核实，使用前必须查询官方 schema，不得臆造子字段名、层级或默认值。
- **动作类型**：`ActionType` 是可选 String。不要因为取值可能是数字就改成 Number；具体取值、语义和写入形式以官方 schema 为准。常见示例 `10` 表示修改策略名称，`11` 表示修改白名单及白名单超时，其他代码不应凭字面推断。
- **输出属性**：已核实 `Fn::GetAtt` 输出包括 `Content`、`PolicyId`、`PolicyName`、`Type`；需要其他输出时先查官方资源定义。

## 操作决策

- 只维护名单时，优先使用 `BlackIpList` / `WhiteIpList`；需要下发结构化策略配置时再进入 `Content`。不要把名单塞进 `Content`，也不要把策略对象拆成多个列表字段。
- 需要引用策略时，优先使用已核实输出 `PolicyId`。输出用途应与业务读取需求一致，不要为了“看起来完整”而引用全部属性。
- Policy 与 Port 没有已核实的属性级互引。若策略必须作用于特定实例或端口，先查官方 schema 找到真实承载字段；不要通过虚构引用或无依据的顺序依赖表达关联。
- 各属性的更新、替换行为未在当前资料中核实。变更前先查官方资源定义，再评估对防护策略的影响。

## 容易踩什么坑

- `Content` 是配置对象，不是列表；嵌套字段未核实前不要自行拼装。
- 黑白名单各自最多 1999 个 IP；超限不是“多提交几次”的问题，应调整名单来源或策略设计。
- `ActionType` 在 schema 中是 String，但常见代码呈数字外观；写入前先确认官方要求的实际写法，不要凭数字外观改类型。
- 策略配置失败可能来自权限、嵌套字段不符合 schema 或数量超限；排查时先对照官方 schema，再检查调用链。
- 不要为了组合 Port 与 Policy 而添加无依据的 `Ref`、`Fn::GetAtt` 或 `DependsOn`。

## 官方依据

`ALIYUN::DDoS::Policy` 的属性、黑白名单上限、`Content` 类型与输出：<https://help.aliyun.com/zh/ros/developer-reference/aliyun-ddos-policy>。
