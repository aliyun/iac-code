# 转发规则配置迁移与既有资源保护

返回[阿里云全球加速 GA 选型指南](knowledge://clouds/aliyun/products/ga/ga.md)。Schema 查询与临时故障处理见[IaC 资源定位与校验](knowledge://clouds/aliyun/products/ga/resource-schema.md)。

本页适用于用 ROS `ALIYUN::GA::ForwardingRules` 新建转发规则，或把已有 GA 实例和监听下的转发策略整理为模板并规划变更。静态约束依据 [ROS `ALIYUN::GA::ForwardingRules` 官方定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-forwardingrules)；生成和变更前仍须核对当前 Schema、产品支持条件与真实云端配置。

## 先区分新建、迁移与只读查询

该资源用于**创建转发规则**，不是只读查询。填写现有实例、监听 ID 或誊写现网规则，只形成期望配置，不证明 ROS 已导入或接管原规则，也不保证自动去重或完成流量切换。

- **同栈新建**：建立或引用目标实例、监听和转发动作依赖的虚拟终端节点组，按同栈资源的实际返回属性传递 ID。
- **复用依赖、新建规则**：使用用户确认或真实查询得到的实例、监听 ID，核对它们属于预期 GA 配置；含 `ForwardGroup` 动作时再核对目标组 ID。不要为补齐模板新建未获要求的依赖。
- **迁移已有规则**：记录现有规则的条件、动作类型与值、`Order`、名称、`Priority`、`RuleDirection` 和关联 ID，并核对原模板与栈状态，明确纳入模板及继续由原方式管理的范围。需要导入或接管时，先确认当前 ROS 是否支持该资源的相应流程并单独验证；路径未确认时按新建理解，评估新旧规则并存、重复匹配、切换和回退影响。
- **只查询现状**：使用当前 GA OpenAPI 的只读接口，不能用创建资源代替查询。创建资源与只读查询支持的返回属性分别按各自文档核对。

迁移范围只有转发规则时，不得为消除冲突或通过校验而静默修改、删除或重建既有 `ALIYUN::GA::Listener`、`ALIYUN::GA::EndpointGroup`、`ALIYUN::GA::EndpointGroups`、`ALIYUN::GA::AclsListenerAssociation`、`ALIYUN::GA::Domain`、`ALIYUN::GA::IpSets`，也不顺带改变监听路由、终端节点组、域名关联及 DNS 记录、加速地域或带宽。确需调整时，应另列授权范围并评估业务影响与回退；监听访问控制的迁移边界见[监听访问控制配置迁移与既有资源保护](knowledge://clouds/aliyun/products/ga/acl-listener-association-migration.md)。

## 核对依赖、输入与规则完整性

`AcceleratorId`、`ListenerId`、`ForwardingRules` 分别表示目标 GA 实例 ID、监听 ID 和转发策略列表，均必填且不允许更新；规则列表支持 1～200 项。每条规则的 `RuleConditions`、`RuleActions` 均必填且不允许更新。完整嵌套字段和条件必选关系以当前 Schema 与官方资源页为准。

输入绑定的对象应逐项核对：`AcceleratorId` 指向目标 GA 实例，`ListenerId` 指向该实例下的监听，`ForwardingRules` 是转发策略列表。迁移或调整时保留未授权变更的原参数、条件表达式和其他字段，不把实例 ID、监听 ID 或规则列表交叉误接。完整参数结构以当前 Schema 与官方资源页为准。

`ForwardGroup` 动作的目标是一个虚拟终端节点组。先确认真实目标组 ID 及其与预期监听、GA 配置的关系；`ForwardingRules` 不创建该终端节点组。其 `RuleActionValue` 是按动作类型填写的 JSON 字符串，官方常见示例使用 `type: endpointgroup` 和 `value: <虚拟终端节点组 ID>`；完整结构以官方定义为准，不把示例当作完整枚举或校验白名单。

## 编排条件、动作与优先级

- `Priority` 可选，取值 1～10000，数值越小优先级越高。迁移时对照现有规则集合评估命中顺序，不只检查单条取值范围。
- `RuleDirection` 可选，官方当前说明默认为 `request`，表示请求方向生效；其他取值和完整约束以官方定义为准，不自行扩写。
- 每个动作项的 `Order`、`RuleActionType` 必填，`RuleActionValue` 按 `RuleActionType` 传对应的 JSON 字符串。`Priority` 决定规则优先级，`Order` 用于动作编排，二者不能互相替代。
- 同一规则的 `ForwardGroup`、`Redirect`、`FixResponse` 三类动作**合计最多一条**；`Rewrite`、`AddHeader`、`RemoveHeader` 必须排在 `ForwardGroup` 前。编排时同时检查动作种类、数量和 `Order`，不凭列表书写顺序推断执行次序。

完整的条件类型、动作取值结构、字段约束与可运行示例见[官方资源定义](https://help.aliyun.com/zh/ros/developer-reference/aliyun-ga-forwardingrules)，局部摘录不能当作完整枚举或校验白名单。

## 按不可更新约束设计变更

`ForwardingRuleName` 虽可选，但名称、优先级、方向、条件和动作均不允许更新；可选不代表创建后可原地修改。修改关联 ID、规则条件、动作、优先级或方向时：

1. 比较完整规则和动作顺序，不假定保存模板或重复提交即可原地生效。
2. 通过当前 ROS 支持的变更预览确认替换、重建或其他实际行为，评估重复命中、`ForwardingRuleIds` 变化、下游引用、业务中断和回退。
3. 只在已验证的迁移或替换路径下受控切换，部署后核对匹配、动作和转发目标；旧规则停用、删除及回退须是显式计划，不能靠删除无关资源或改绑其他监听规避冲突。

## 返回属性、条件与校验边界

创建型 `ALIYUN::GA::ForwardingRules` 的可用返回属性为 `ForwardingRuleIds`。需要转发规则 ID 列表时用 `Fn::GetAtt` 读取，不能用输入规则、目标组 ID 或 `Ref` 代替，也不能套用只读查询的返回字段。资源按条件启用时，引用它的输出也应使用一致的有效条件，避免资源未启用时求值；只改变启用分支时复用调用方指定的既有条件，并保留其余未授权变更的配置。

JSON 解析、本地 ROS 校验或 Schema 检查只能确认相应结构，不证明既有规则已导入，也不承诺云端创建、替换、流量切换或回退成功；实际结果须由变更预览和云端状态查询确认。Schema 或运行时查询暂时失败时如实报告；不推断资源不受支持，也不静默改用另一套 IaC。
