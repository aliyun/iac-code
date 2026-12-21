# IP 白名单分组配置条件与排查

相关入口：[Redis 选型指南](knowledge://clouds/aliyun/products/redis/redis.md)。

## 何时采用

`ALIYUN::REDIS::Whitelist` 用于为 Redis 实例设置 IP 白名单，控制允许访问实例的来源地址；它依赖一个已存在的实例，不创建实例。适合把控制台维护的来源网段纳入模板、用模板调整某个分组的 IP 列表，或排查控制台看不到分组、改分组名或属性不生效等问题。多个来源地址能否一次写入、是否需要拆分分组，先按下文「IP 列表写入前校验与超限决策」判断。白名单只决定来源是否放行，公网入口仍需单独申请，见[申请公网连接地址](knowledge://clouds/aliyun/products/redis/public-connection.md)。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-whitelist)

## 资源依赖与分组选择

- 依赖已存在实例：`InstanceId` 必填，指向目标实例；实例必须已存在，否则资源创建失败。与实例同栈创建时用 `Ref` 引用实例资源，复用已有实例时由参数传入实例 ID。
- 一个资源只声明一个白名单分组：分组名由 `SecurityIpGroupName` 指定，未填写时取默认值 `default`，写入目标是实例的默认分组，而不是新建自定义分组。实例可能同时存在默认分组与自定义分组，写入前先核对目标分组的名称、属性和现有 IP 列表，确认纳管对象。
- 写入前用只读查询核对目标分组：调用 `DescribeSecurityIps`（请求参数为 `InstanceId`）返回实例现有白名单分组，响应 `SecurityIpGroups.SecurityIpGroup[]` 中每个分组的 `SecurityIpGroupName`、`SecurityIpGroupAttribute`、`SecurityIpList` 分别对应分组名、分组属性与 IP 列表；返回的 `SecurityIpGroupAttribute` 可用来核对控制台不显示的 `hidden` 分组。`SecurityIpList` 与本资源输出属性 `SecurityIps` 的区别见下文「易错边界」。[DescribeSecurityIps](https://help.aliyun.com/zh/redis/developer-reference/api-r-kvstore-2015-01-01-describesecurityips-redis)
- 需要维护多个分组时分别声明资源。分组名长度 2~32 个字符，以小写字母开头，可含大小写字母、数字与下划线，并以字母或数字结尾；该约束来自官方 schema 的 `AllowedPattern` 与 `Length`，写入前可经 ROS `GetResourceType` 查询 `ALIYUN::REDIS::Whitelist` 的当前 schema 复核。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-whitelist)

## 更新边界与变更路径

依据[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-whitelist)，四项属性中只有 IP 列表允许更新：

- 不允许更新：`InstanceId`、`SecurityIpGroupName`、`SecurityIpGroupAttribute`。创建后不能通过普通更新栈更换实例、修改分组名或修改分组属性；要纳管自定义分组，创建资源时就写准分组名。
- 允许更新：`SecurityIps`。IP 列表可在创建后通过更新栈原地调整，无需替换资源。

决策规则：只调整 IP 列表→原地更新；改分组名、分组属性或关联实例→普通更新栈无法原地完成，按新建资源规划变更路径。

ROS 默认不允许替换更新（`UpdateStack` 的 `ReplacementOption` 默认 `Disabled`），修改不可更新属性不会自动触发删除重建。[UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack)

- 新建目标分组资源：按新的分组名和属性声明一个 Whitelist 资源（先确认该分组名未被占用），确认新分组已放通所需来源后再处理旧分组资源。
- 显式启用替换更新：确认该资源支持替换更新后，在控制台更新资源栈时开启或置 `ReplacementOption=Enabled`，由 ROS 删除并重建资源，需评估白名单策略中断与来源放通的影响。[替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)
- 两条路径都要先核对目标分组现状，避免新旧分组同时放通导致访问范围失控。删除旧分组资源对分组本身的影响，操作前按官方资源定义核对或在测试环境验证。

## 默认分组与可见性排查

- 未填 `SecurityIpGroupName` 时取默认值 `default`。写入前核对目标分组现状，确认写入对象是实例的默认分组，而不是新建自定义分组；来源范围是否齐全按下文「写入前校验清单」核对。
- `SecurityIpGroupAttribute` 可选，默认为空；取值为 `hidden` 时，控制台不显示该白名单分组。控制台看不到分组时，先确认它是否为 `hidden` 属性分组：以模板、ROS 资源记录、`Fn::GetAtt` 返回值或 `DescribeSecurityIps` 返回的实际配置为准，不要仅凭控制台判断分组不存在，也不要重复创建同名分组。
- 官方文档只说明 `hidden` 影响控制台展示，未说明它会停用分组或改变访问控制；排查连通性时以实际 IP 列表为准。

## IP 列表写入前校验与超限决策

依据[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-whitelist)，`SecurityIps` 必填且允许更新，是英文逗号分隔的字符串；列表项支持单个 IP 与 CIDR 网段（常见示例 `10.23.12.24`、`10.23.12.24/24`），CIDR 前缀长度范围为 1~32；一个白名单分组的 IP 列表最多 1000 个。完整格式、属性表与可运行示例见该官方文档。

### 写入前校验清单

把多个来源地址纳入模板或更新某分组 IP 列表前逐项核对，全部通过再提交：

1. 分隔符：整份列表用英文逗号分隔；中文逗号、分号或 JSON 数组都不是官方文档规定的写法。
2. 逐项格式：每项是单个 IP 或 CIDR 网段；CIDR 写作 `地址/前缀长度`，前缀长度在 1~32 之间。
3. 容量预检：统计列表项总数（单 IP 与网段均计入），确认不超过 1000 个；超过则转入下文「超限分组决策」，不要原样提交。
4. 既有列表复核：先用 `DescribeSecurityIps` 读取目标分组现有 IP 列表（查询口径见上文「资源依赖与分组选择」），确认仍在使用的来源都保留在模板列表中，避免更新后漏放通；同时核对是否把应收紧的宽泛来源一并照抄。
5. 全放行地址：列表中出现 `0.0.0.0/0` 时，先按下文「全放行确认条件」单独决策，不要当作普通网段照抄。

### 超限分组决策

- 单个分组列表超过 1000 个地址时不能一次写入：先按来源属性（业务、环境或客户端网段）评估拆分为多个分组，每个分组声明一个 `ALIYUN::REDIS::Whitelist` 资源，各自列表不超过 1000 个；不要截断列表或拆散地址提交。
- 拆分前复核既有分组与列表：确认新分组名未被占用、仍在使用的来源都落入某个分组，避免拆分后漏放通；分组名约束与更新边界见上文「资源依赖与分组选择」与「更新边界与变更路径」。
- 不要用 `0.0.0.0/0` 规避容量或格式校验：超限走拆分分组路径，全放行按下文条件单独确认。

### 全放行确认条件

`0.0.0.0/0` 是官方格式示例中出现的写法，按 CIDR 语义匹配任意来源，等于放行全部来源。仅在同时满足以下条件时选用：

- 有明确的全放行业务需求，而不是为了省事、规避格式预检或绕开 1000 个上限；
- 已确认该分组所属实例接受任意来源访问的风险；实例有公网地址时，暴露面会随公网可达性扩大；
- 生产环境默认按主指南「网络配置」把白名单收紧到应用服务器网段，全放行只作为显式决策并保留收紧计划。

任一条件不满足时改用明确的来源网段；因列表超限而考虑全放行时，回到「超限分组决策」拆分分组。

## 排查步骤

1. 确认目标实例与分组名（未填时为 `default`），用只读查询 `DescribeSecurityIps` 核对当前生效的 IP 列表与分组属性，不要只依赖控制台展示。
2. 控制台不显示分组：先核对 `SecurityIpGroupAttribute` 是否为 `hidden`，再以 `DescribeSecurityIps` 返回的实际分组与 IP 列表为准，不要只凭控制台、模板或记忆判断。
3. 改分组名或分组属性后没有变化：这两个属性不允许更新，普通更新栈不会原地修改；按新建资源规划，并确认新旧分组的 IP 列表与客户端引用。
4. 更新 IP 列表后仍不通：按上文「写入前校验清单」复核分隔符、CIDR 前缀、容量与客户端来源地址是否在列表内；公网访问还需确认公网地址与端口，见[申请公网连接地址](knowledge://clouds/aliyun/products/redis/public-connection.md)。
5. 纳管既有分组：写入前核对目标分组现状；ROS 删除资源对分组的影响以官方资源定义为准，不要把删除资源当作清理分组的唯一手段。

## 易错边界

- 官方资源定义中还带有「不能修改系统生成的白名单」的限制（现有资料未给出完整适用范围）；纳管或更新既有分组前先确认目标分组是否属于系统生成，更新被拒绝时核对这一限制，完整表述以官方资源定义为准。
- 跨资源套用输入或输出：本资源的必填输入是 `InstanceId` 与 `SecurityIps`，可选输入是 `SecurityIpGroupName` 与 `SecurityIpGroupAttribute`；`ConnectionStringPrefix`、`ConnectionType`、`Port` 与输出 `ConnectionString` 属于 `ALIYUN::REDIS::Connection`（见[申请公网连接地址](knowledge://clouds/aliyun/products/redis/public-connection.md)）。把另一资源的输入填进本资源，或把它的返回属性套到本资源上，都会让模板校验或取值失败。
- 属性值只绑定承载该值的参数：本资源的输入只有 `InstanceId`、`SecurityIpGroupName`、`SecurityIpGroupAttribute`、`SecurityIps` 四项，分别对应实例、分组名、分组属性与 IP 列表；仅用于控制资源是否启用的开关参数通过资源或输出的 `Condition` 生效，不要把它的取值写成本资源某个属性的值。
- 混淆只读查询字段与资源输出：`DescribeSecurityIps` 响应中的 `SecurityIpList` 是 API 字段，本资源 `Fn::GetAtt` 输出的对应属性是 `SecurityIps`；`SecurityIpGroupName`、`SecurityIpGroupAttribute` 两处同名。核对现状读 API 响应，栈输出与下游引用按资源输出属性名取值，不要把 `SecurityIpList` 写进 `Fn::GetAtt`。
- 只改 IP 列表却漏掉既有来源：模板中的 `SecurityIps` 是该分组要维护的 IP 列表，写入前按上文「写入前校验清单」核对分组内是否还有模板未列出的来源网段，避免更新后漏放通仍在使用的客户端。

## 返回值与参数化

- `Fn::GetAtt` 可读 `SecurityIpGroupName`、`SecurityIpGroupAttribute`、`SecurityIps`；栈输出或下游引用按这三个属性名取值，不要假设存在实例 ID 等其他输出。栈输出的取值写在 `Value` 并用 `Fn::GetAtt` 指定资源与属性，官方 Outputs 语法未列 `Type`，不参与取值；官方返回值未列 `Ref`，不要用 `Ref` 引用本资源自身代替 `Fn::GetAtt`（输入侧用 `Ref` 引用实例资源是另一回事）。[Outputs](https://help.aliyun.com/zh/ros/user-guide/outputs)
- 参数化时 `InstanceId`、`SecurityIpGroupName`、`SecurityIpGroupAttribute`、`SecurityIps` 均为 `String` 参数；`SecurityIps` 是英文逗号分隔的字符串，不是 JSON 数组，参数类型仍用 `String`。完整属性表、可运行示例与常见场景见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-whitelist)。
- 必填用「无默认值」表达：承载外部输入的参数不写 `Default` 即为必填，创建栈时未传值且无默认值会直接报错；不要补写 `Required: true`——`Required` 仅在前端体现必填展示，不影响校验，也不能替代无默认值。未明确要求时参数定义只保留 `Type` 与指定元数据（如 `AllowedValues`、`NoEcho`）。[ROS 参数语法](https://help.aliyun.com/zh/ros/user-guide/overview-10)
