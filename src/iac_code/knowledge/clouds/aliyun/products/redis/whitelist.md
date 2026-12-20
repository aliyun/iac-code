# IP 白名单分组配置条件与排查

相关入口：[Redis 选型指南](knowledge://clouds/aliyun/products/redis/redis.md)。

## 何时采用

`ALIYUN::REDIS::Whitelist` 用于为 Redis 实例设置 IP 白名单，控制允许访问实例的来源地址；它依赖一个已存在的实例，不创建实例。适合把控制台维护的来源网段纳入模板、用模板调整某个分组的 IP 列表，或排查控制台看不到分组、改分组名或属性不生效等问题。白名单只决定来源是否放行，公网入口仍需单独申请，见[申请公网连接地址](knowledge://clouds/aliyun/products/redis/public-connection.md)。[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-whitelist)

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

- 未填 `SecurityIpGroupName` 时取默认值 `default`。写入前核对目标分组现状，确认写入对象是实例的默认分组，而不是新建自定义分组；模板中的 IP 列表应包含业务需要的全部来源地址，避免漏掉仍在使用的网段。
- `SecurityIpGroupAttribute` 可选，默认为空；取值为 `hidden` 时，控制台不显示该白名单分组。控制台看不到分组时，先确认它是否为 `hidden` 属性分组：以模板、ROS 资源记录、`Fn::GetAtt` 返回值或 `DescribeSecurityIps` 返回的实际配置为准，不要仅凭控制台判断分组不存在，也不要重复创建同名分组。
- 官方文档只说明 `hidden` 影响控制台展示，未说明它会停用分组或改变访问控制；排查连通性时以实际 IP 列表为准。

## IP 列表约束

依据[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-whitelist)：

- `SecurityIps` 必填，多个 IP 之间用英文逗号分隔；中文逗号、分号都不是文档规定的分隔符。
- 官方示例给出单个 IP 与 CIDR 网段两种写法（如 `10.23.12.24`、`10.23.12.24/24`），CIDR 前缀长度范围为 1~32。
- 一个分组最多 1000 个 IP。
- 官方格式示例中出现 `0.0.0.0/0`，该写法代表任意来源；生产环境不要照抄，按主指南「网络配置」把白名单收紧到应用服务器网段。

## 排查步骤

1. 确认目标实例与分组名（未填时为 `default`），用只读查询 `DescribeSecurityIps` 核对当前生效的 IP 列表与分组属性，不要只依赖控制台展示。
2. 控制台不显示分组：先核对 `SecurityIpGroupAttribute` 是否为 `hidden`，再以 `DescribeSecurityIps` 返回的实际分组与 IP 列表为准，不要只凭控制台、模板或记忆判断。
3. 改分组名或分组属性后没有变化：这两个属性不允许更新，普通更新栈不会原地修改；按新建资源规划，并确认新旧分组的 IP 列表与客户端引用。
4. 更新 IP 列表后仍不通：确认客户端来源地址在列表内、分隔符为英文逗号、CIDR 前缀在 1~32 之间且不超过 1000 个；公网访问还需确认公网地址与端口，见[申请公网连接地址](knowledge://clouds/aliyun/products/redis/public-connection.md)。
5. 纳管既有分组：写入前核对目标分组现状；ROS 删除资源对分组的影响以官方资源定义为准，不要把删除资源当作清理分组的唯一手段。

## 易错边界

- 官方资源定义中还带有「不能修改系统生成的白名单」的限制（现有资料未给出完整适用范围）；纳管或更新既有分组前先确认目标分组是否属于系统生成，更新被拒绝时核对这一限制，完整表述以官方资源定义为准。
- 跨资源套用输入或输出：本资源的必填输入是 `InstanceId` 与 `SecurityIps`，可选输入是 `SecurityIpGroupName` 与 `SecurityIpGroupAttribute`；`ConnectionStringPrefix`、`ConnectionType`、`Port` 与输出 `ConnectionString` 属于 `ALIYUN::REDIS::Connection`（见[申请公网连接地址](knowledge://clouds/aliyun/products/redis/public-connection.md)）。把另一资源的输入填进本资源，或把它的返回属性套到本资源上，都会让模板校验或取值失败。
- 属性值只绑定承载该值的参数：本资源的输入只有 `InstanceId`、`SecurityIpGroupName`、`SecurityIpGroupAttribute`、`SecurityIps` 四项，分别对应实例、分组名、分组属性与 IP 列表；仅用于控制资源是否启用的开关参数通过资源或输出的 `Condition` 生效，不要把它的取值写成本资源某个属性的值。
- 混淆只读查询字段与资源输出：`DescribeSecurityIps` 响应中的 `SecurityIpList` 是 API 字段，本资源 `Fn::GetAtt` 输出的对应属性是 `SecurityIps`；`SecurityIpGroupName`、`SecurityIpGroupAttribute` 两处同名。核对现状读 API 响应，栈输出与下游引用按资源输出属性名取值，不要把 `SecurityIpList` 写进 `Fn::GetAtt`。
- 只改 IP 列表却漏掉既有来源：模板中的 `SecurityIps` 是该分组要维护的 IP 列表，写入前核对分组内是否还有模板未列出的来源网段，避免更新后漏放通仍在使用的客户端。

## 返回值与参数化

- `Fn::GetAtt` 可读 `SecurityIpGroupName`、`SecurityIpGroupAttribute`、`SecurityIps`；栈输出或下游引用按这三个属性名取值，不要假设存在实例 ID 等其他输出。官方返回值未把 `Ref` 列为本资源的返回属性，不要用 `Ref` 引用本资源自身代替 `Fn::GetAtt` 读取分组名、分组属性或 IP 列表（输入侧用 `Ref` 引用实例资源是另一回事）。
- 参数化时 `InstanceId`、`SecurityIpGroupName`、`SecurityIpGroupAttribute`、`SecurityIps` 均为 `String` 参数；`SecurityIps` 是英文逗号分隔的字符串，不是 JSON 数组，参数类型仍用 `String`。完整属性表、可运行示例与常见场景见[官方 ROS 文档](https://help.aliyun.com/zh/ros/developer-reference/aliyun-redis-whitelist)。
