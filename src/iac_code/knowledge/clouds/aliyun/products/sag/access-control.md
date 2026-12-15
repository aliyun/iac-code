# 配置 SAG 访问控制

## 何时采用

- 需要为 SAG 流量建立集中管理、可复用的访问控制时，创建 `ALIYUN::SAG::ACL`。该资源只创建访问控制对象；规则内容和作用实例由后续资源决定。
- 访问控制只对 SAG 硬件实例和 SAG App 实例生效：SAG App 实例的访问控制功能默认不开放，需先向客户经理申请开通；基于应用的访问控制规则仅 SAG 硬件实例支持。设计前先确认目标实例形态与功能开通状态，见[访问控制概述](https://help.aliyun.com/zh/sag/user-guide/acl-overview)。
- 复用存量 `AclId` 还是同栈重建载体的取舍，以及把控制台或手工维护的存量访问控制迁进模板栈时的改名/重建区分与先建后切保护顺序，见[迁移存量 SAG 访问控制](knowledge://clouds/aliyun/products/sag/migrate-acl.md)。
- 仅创建 `ALIYUN::SAG::App` 不要求先创建 ACL；两者是否同时出现由业务管控方案决定。

## 依赖与顺序

1. 创建或复用 ACL。同栈创建时，通过 `ALIYUN::SAG::ACL` 的输出属性 `AclId` 引用访问控制实例，不要把 `Name` 当作实例 ID。
2. 添加规则时使用 `ALIYUN::SAG::ACLRule`，其必填属性 `AclId` 引用 ACL 实例；规则方向、策略、网段、端口与协议等语义字段以[官方 ACLRule schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclrule)为准。该资源输出 `AcrId`，可用于规则级跟踪。
3. 需要让 ACL 作用于网关实例时，使用 `ALIYUN::SAG::ACLAssociation` 绑定，同时提供必填的 `SmartAGId` 与 `AclId`；绑定关系见[官方 ACLAssociation schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclassociation)。
4. 若网关实例来自 SAG APP，可引用 `ALIYUN::SAG::App` 的 `SmartAGId` 输出；复用已有实例时，由调用方提供实例 ID。绑定资源没有返回值。绑定和规则同时引用 `AclId` 时，都只依赖 ACL 载体。若在同一栈内创建规则并绑定，须在 `ACLAssociation` 的资源定义上通过 `DependsOn` 写明须先创建的规则逻辑 ID，或先建齐规则并核实后再单独绑定，避免空 ACL 先作用于流量。

## 配置决策

- `Name` 是 ACL 的必填属性：长度为 2~128 个字符，必须以字母或中文开头，可包含数字、点号（`.`）、下划线（`_`）和短横线（`-`），且不能以 `http://` 或 `https://` 开头；约束来自[官方 ACL schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-acl)。
- 命名约束是服务端对 `Name` 的校验，资源定义不要求把它们镜像为模板参数约束；是否镜像由调用方交付要求决定。
- 参数与输出的描述类元数据不属于 `ALIYUN::SAG::ACL` 资源 schema：官方定义只规定 `Name` 输入与 `AclId` 返回，未要求模板层描述字段；是否写入由调用方明确要求决定，不要把它们当作资源自身的属性或约束。
- 输入与返回值分工：官方 `ALIYUN::SAG::ACL` 属性表仅含 `Name`（String）一项输入，返回值只定义 `AclId`，用 `Fn::GetAtt` 读取。`AclId` 是创建后的只读返回，不能写成输入属性；不要把 `Name` 或输入参数当作实例 ID 的替代，也不要期待未列出的返回属性。`SmartAGId` 来自 `ALIYUN::SAG::App` 的输出或调用方提供的存量实例 ID，不是 ACL 的输出；逐个资源核对必填绑定，不要把另一资源的输入误用进来。
- 规则的必填项不止 `AclId`：`ALIYUN::SAG::ACLRule` 还必填 `Direction`、`SourceCidr`、`DestCidr`、`SourcePortRange`、`DestPortRange`、`Policy`、`IpProtocol`，`Priority`、`Name`、`Description`、`Type` 等为可选；方向、策略、协议的取值枚举以[官方 ACLRule schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclrule)为准，不要按部分摘录推断完整枚举。
- 规则名不要套用载体名的约束：`ALIYUN::SAG::ACLRule` 的 `Name` 可选、2~100 个字符、必须以英文字母开头，可包含字母、数字、下划线（`_`）和短划线（`-`），与上面 ACL `Name` 的规则不同；把控制台里以中文开头的规则名直接搬进模板会创建失败。
- ACL 名称只影响可读性和控制台识别，不决定规则方向、策略或绑定对象；规则语义在 `ALIYUN::SAG::ACLRule` 中配置。
- 条件创建 ACL 时，资源与引用 `AclId` 的输出或后续资源应保持同一条件，避免资源被环境跳过后仍尝试取属性。
- `ALIYUN::SAG::ACL` 用于创建访问控制对象，不提供只读查询，也不覆盖所有存量管理操作。创建与只读查询支持的返回属性不同：复用存量 ACL 或规则前，用下文的查询入口核对现状；ROS 侧是否存在 SAG ACL 的只读资源未核实，需要时查官方 ROS 资源目录，不要臆造数据源类型或其输出。

## 关键约束与配额

- 实例类型创建后不可修改：官方说明创建访问控制实例后不支持修改实例类型，且硬件实例与 App 实例支持的匹配元素不同。跨形态调整不能靠改类型完成；`ALIYUN::SAG::ACL` 官方属性表只有 `Name`，未给出实例类型输入，类型如何确定需查官方资源定义与控制台，不要推断。
- 配额（官方标注均无法调整）：一个 SAG 硬件实例或 SAG App 实例可关联 1 个访问控制实例；一个访问控制实例可创建 50 条访问控制规则；一个阿里云账号可创建 10 个访问控制实例。绑定因此是排他的，同一网关实例不能同时挂新旧两个 ACL；新建载体或补规则前先确认配额余量。以上均见[访问控制概述](https://help.aliyun.com/zh/sag/user-guide/acl-overview)。
- 规则匹配语义：按优先级从高到低逐条匹配，`Priority` 数值越小优先级越高（[官方 ACLRule schema](https://help.aliyun.com/zh/ros/developer-reference/aliyun-sag-aclrule) 给出取值 1~100、默认 1）；同优先级时拒绝策略优先，策略也相同时按源/目的网段最长匹配优先，再相同则最先配置的规则优先；命中即停止匹配，未命中任何规则时系统允许流量通过（见[访问控制概述](https://help.aliyun.com/zh/sag/user-guide/acl-overview)）。所以规则优先级和同优先级规则的配置先后都会改变最终策略，而规则为空的 ACL 一旦被绑定就等同于放行全部流量。

## 查询与核实入口

- 查规则：`DescribeACLAttribute`（必填 `RegionId`、`AclId`）返回该访问控制实例下的规则列表 `Acrs`，含方向、协议、源/目的网段、端口范围、策略、优先级与 `AcrId`，用于核对规则是否按目标策略建齐，见[官方 API](https://help.aliyun.com/zh/sag/developer-reference/api-smartag-2018-03-13-describeaclattribute)。
- 查绑定：`DescribeSmartAccessGatewayAttribute`（必填 `RegionId`、`SmartAGId`）返回 `AclIds.AclId`，即该网关实例当前绑定的访问控制实例 ID，用于确认绑定实际指向哪个载体，见[官方 API](https://help.aliyun.com/zh/sag/developer-reference/api-smartag-2018-03-13-describesmartaccessgatewayattribute)。
- 绑定语义：官方 `AssociateACL`（必填 `RegionId`、`AclId`、`SmartAGId`）把访问控制绑定到网关实例，与 `ALIYUN::SAG::ACLAssociation` 对应，见[官方 API](https://help.aliyun.com/zh/sag/developer-reference/api-smartag-2018-03-13-associateacl)。分阶段切换、解绑与失败回退见[迁移存量 SAG 访问控制](knowledge://clouds/aliyun/products/sag/migrate-acl.md)。
- 上述接口是 SAG 产品 API，不是 ROS 只读资源；返回字段以官方 API 文档为准，不要把它们当作 ROS 资源的 `Fn::GetAtt` 输出。

## 容易踩的坑

- 不要把 `Direction`、`SourceCidr`、`DestCidr`、`Policy` 等规则字段写进 `ALIYUN::SAG::ACL` 的 `Properties`；它们属于 `ALIYUN::SAG::ACLRule`。
- 不要因 ACL 与 App 同属 SAG 就假定 App 自动挂载 ACL；绑定必须由 `ALIYUN::SAG::ACLAssociation` 或等价官方操作完成。
- `ALIYUN::SAG::ACLAssociation` 没有输出属性；不能从绑定资源反查实例 ID 或 ACL ID，反查现状用上文的查询入口。
- 仅创建 ACL 并输出 `AclId` 不代表访问控制生效；还需规则和网关实例绑定。
- 未覆盖字段不要按 API、SDK 或控制台参数名推断 ROS 属性层级，先查询官方资源 schema。

返回产品入口：[智能接入网关 SAG 产品入口](knowledge://clouds/aliyun/products/sag/sag.md)。
