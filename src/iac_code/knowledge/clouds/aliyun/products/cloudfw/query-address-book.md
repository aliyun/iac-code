# 查询并复用地址簿

[返回云防火墙产品入口](knowledge://clouds/aliyun/products/cloudfw/cloudfw.md)

`DATASOURCE::CLOUDFW::AddressBook` 用于按 `GroupUuid` 只读查询已有地址簿，让同一模板中的其他配置读取其属性。它不会创建或修改地址簿，也不会把地址簿绑定到访问控制策略。字段定义见 [ROS AddressBook 数据源定义](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudfw-addressbook)，产品操作边界见[管理地址簿](https://help.aliyun.com/zh/cloud-firewall/cloudfirewall/manage-address-books)。

## 何时采用及查询前提

需要复用已有 IP、端口或域名地址簿，并由模板读取其当前信息时使用该数据源。先确认目标类型和后续用途，不要仅凭名称匹配。

`GroupUuid` 是必填 String，可来自真实 UUID 字面值、已声明 String 参数的 `Ref`，或其他已声明资源官方文档明确提供的地址簿 UUID 输出。后者会形成栈内引用依赖；外部 UUID 则要求目标已存在且调用方有查询权限。

`ALIYUN::CLOUDFW::Instance` 没有 `GroupUuid` 输出，该数据源也没有 `InstanceId` 输出，不能为了“配套”虚构实例依赖。需要创建地址簿、写入地址或配置策略时，应另查对应 ROS 类型与 schema，不能凭产品 API 名称推断字段。

若数据源位于条件分支，引用其结果的资源和 Outputs 应使用一致条件，避免未执行查询时仍求值。

## 按用途选择输出

通过 `Fn::GetAtt` 读取数据源输出时，按下游需要选择，不要把输出名写进 `Properties`：

- 核对对象身份：`GroupName`、`GroupUuid`、`GroupType`、`Description`。
- 获取地址内容、数量或引用信息：`AddressList`、`AddressListCount`、`ReferenceCount`。
- 分析 ECS 标签自动匹配：`AutoAddTagEcs`、`TagRelation`、`Tags`。其中 `AutoAddTagEcs` 表示是否自动把新匹配标签的 ECS 公网 IP 加入地址簿。

`AddressList`、`TagRelation`、`Tags` 等复合输出的内部结构以官方 schema 为准，不要假定它们都是可直接拼接的字符串。地址个数、引用次数等查询结果也不是创建或修改地址簿的输入。

## 刷新策略与数据新鲜度

`RefreshOptions` 控制堆栈更新时的数据源刷新策略，官方 schema 摘要列出的取值为 `Always`、`Never`；其中 `Never` 表示堆栈更新时不刷新。需要本次更新重新读取地址簿时，不应沿用 `Never`；默认行为和其他取值的完整语义以当前资源定义为准。

该属性只控制堆栈更新时的刷新，不控制首次创建时能否找到地址簿，也不能修复错误或无权访问的 UUID。不能在未检查该属性时假定每次更新都获得新数据。

## 策略复用与删除边界

以下规则属于产品侧地址簿生命周期，不是数据源属性的扩展：

- 智能推荐地址簿不支持修改或删除，其地址列表由系统自动维护并周期性更新，更新会自动生效于关联策略；仅在接受该自动更新行为时采用。
- 自定义地址簿被访问控制策略引用时不支持删除。删除前应结合 `ReferenceCount` 与控制台实际引用核对依赖，不能因为数据源仍能查询就认定可以删除。
- 地址簿类型及 ACK 地址簿的同步节点不可修改；需要改变这些属性时，应重新设计地址簿及策略迁移，而非期待数据源更新原对象。

查询成功只说明指定地址簿可读取，不证明地址内容符合策略意图或已被策略引用。排查时依次区分 UUID 是否指向目标、堆栈是否按预期刷新、地址簿是否已被策略引用；需要写入时另行查询对应资源。模板层面的检查不能替代实际数据、权限和策略效果的云端核验。
