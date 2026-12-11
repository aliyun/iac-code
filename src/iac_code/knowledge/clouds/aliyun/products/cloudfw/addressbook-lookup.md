# 查询并复用已有地址簿

本页覆盖 `DATASOURCE::CLOUDFW::AddressBook` 的使用判断与引用边界，属性完整定义见[官方资源文档](https://help.aliyun.com/zh/ros/developer-reference/datasource-cloudfw-addressbook)。

## 何时采用

访问控制策略或模板输出需要引用地址簿内容时，用本数据源按 UUID 只读查询云端已存在的地址簿；它不创建、不修改地址簿。地址簿在栈外维护、模板只读取时优先复用已有资源。

## 依赖与 UUID 来源

- `GroupUuid`（string，唯一必填）是地址簿的唯一标识 ID，必须指向云端已存在的地址簿，由调用方提供：经 `Ref` 引用已声明参数、直接给字面 UUID，或经 `Fn::GetAtt` 取自其他已声明资源的合法输出属性（后者形成对该资源的依赖）。不得填写臆造 UUID。
- `Fn::GetAtt` 只能获取已声明资源（含数据源资源）在官方输出列表内的属性；参数与伪参数不能作为被取属性的对象，引用参数用 `Ref`。
- `GroupUuid` 不是 `ALIYUN::CLOUDFW::Instance` 的输出属性，实例与数据源无创建依赖，可独立声明，不得虚构从实例取 UUID 的引用。

## 复用已有还是同栈创建

- 复用已有地址簿：直接声明本数据源，UUID 由调用方提供，适合地址簿在栈外维护的场景。
- 同栈新建地址簿或配置访问控制策略：相应创建类、策略类资源的类型与字段不在本知识覆盖范围内，先查官方 ROS 资源目录与 `GetResourceType` schema 确认后再写，不臆造类型名或字段；本数据源输出可作为其输入来源。

## 堆栈更新时的刷新策略

`RefreshOptions`（string，可选）AllowedValues：`Always`、`Never`，控制资源栈更新时数据源资源的刷新策略。官方摘录只给出 `Never` 的部分描述（更新时从不刷新数据源）且描述截断，两种取值的完整语义以官方资源文档为准。选择时考虑地址簿内容是否会在栈外变化：标签型地址簿会按 `AutoAddTagEcs` 自动把新匹配标签的 ECS 公网 IP 加入地址簿，内容可能随 ECS 新购或标签修改而变化。未确认刷新语义前，不要向调用方断言刷新行为。

## 可用输出与引用边界

`Fn::GetAtt` 可取的输出属性（官方返回值清单）：`AddressList`、`AddressListCount`、`AutoAddTagEcs`、`Description`、`GroupName`、`GroupType`、`GroupUuid`、`ReferenceCount`、`TagRelation`、`Tags`。按用途理解：

- 标识与描述：`GroupName` 地址簿名称、`Description` 描述信息、`GroupType` 地址簿类型、`GroupUuid` 唯一标识 ID。
- 地址内容：`AddressList` 地址列表、`AddressListCount` 地址簿中包含地址的个数。
- 标签自动添加：`AutoAddTagEcs` 是否自动添加新匹配标签的 ECS（新购且完成标签设置的 ECS 或修改标签的 ECS）公网 IP 到地址簿、`Tags` 支持自动添加的待匹配 ECS 标签信息、`TagRelation` 多个 ECS 标签间的关系。
- 引用情况：`ReferenceCount` 地址簿被引用次数。

只能从已声明的该数据源资源获取上述属性，供模板 Outputs 或下游策略类配置引用；列表之外的属性名不得获取。复合输出（如 `AddressList`、`Tags`）的内部结构以官方 schema 为准，不凭猜测拆解字段。

最短局部片段（常见示例，尖括号为占位符，完整属性见官方定义）：

```json
"<地址簿逻辑ID>": {
  "Type": "DATASOURCE::CLOUDFW::AddressBook",
  "Properties": { "GroupUuid": { "Ref": "<地址簿UUID参数名>" } }
}
```

输出引用形如 `{"Fn::GetAtt": ["<地址簿逻辑ID>", "AddressList"]}`。

## 易错点

- 查询前提是地址簿已在云端存在；UUID 无效时查询无法返回目标地址簿。
- 「查询到地址簿」不等于「访问控制策略已生效」，策略侧配置另行核对官方 schema。
