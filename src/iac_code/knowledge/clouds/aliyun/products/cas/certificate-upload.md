# 上传并纳管已有证书（ALIYUN::CAS::Certificate）

已有 PEM 证书和私钥可用 ROS 纳管，或通过控制台、CLI 直接上传。需要签发新证书时，先[选择申请方式](knowledge://clouds/aliyun/products/cas/cas.md)。

## 输入约束

[ALIYUN::CAS::Certificate](https://help.aliyun.com/zh/ros/developer-reference/aliyun-cas-certificate) 的输入均为 String。

- 必填 `Cert`、`Key`（PEM 内容）和账号内唯一的 `Name`。私钥参数设置 `NoEcho: true`。
- 可选 `Lang` 和 `SourceIp`。需要限定语言时先查官方枚举，指定请求来源时填写 `SourceIp`。

资源属性示例，参数名按实际模板替换。

```json
{
  "Properties": {
    "Cert": { "Ref": "<证书PEM参数名>" },
    "Key": { "Ref": "<私钥PEM参数名>" },
    "Name": { "Ref": "<证书名称参数名>" }
  }
}
```

## 参数与输出

[ROS 参数规则](https://help.aliyun.com/zh/ros/user-guide/overview-10)同样适用于申请和下单。

- 必填参数省略 `Default`。设置默认值后，调用方可以省略该输入。前端展示字段 `Required` 不控制校验。

- 按用户要求设置 `AllowedValues` 和格式限制，枚举须与资源定义一致。敏感参数用 `NoEcho: true`。
- `Description`、`Label`、`AssociationProperty` 和 `AssociationPropertyMetadata` 写在参数定义中。PEM 和证书名称没有已确认的关联值，按需查[参数规范](knowledge://clouds/aliyun/products/ros/template-parameters.md)。

必填开关与敏感 JSON 参数示例。

```json
{
  "<开关参数名>": { "Type": "String", "AllowedValues": ["<值1>", "<值2>"] },
  "<Json输入参数名>": { "Type": "Json", "NoEcho": true }
}
```

- 按环境创建时，资源和输出使用[相同条件](knowledge://clouds/aliyun/products/cas/cas.md)。
- 用 `{"Fn::GetAtt": ["Certificate", "CertId"]}` 获取证书 ID，其中 `Certificate` 是资源逻辑 ID。

## 到期换发或更换证书材料的迁移判断

1. 五项属性均不可更新。改参数引用或改名也会改变属性值。
2. 材料未变且满足需求时复用 `CertId`。换发时用新逻辑 ID 和未占用的 `Name` 上传新证书。
3. 确认新 `CertId` 后切换栈内引用、Outputs 和栈外配置，验证生效后再退役旧证书。
4. 保留旧证书时先更新栈，将旧资源的 `DeletionPolicy` 改为 `Retain`，再移除声明和输出引用。证书和名称仍保留在账号中。

## 更新语义与替换路径

- [UpdateStack](https://help.aliyun.com/zh/ros/developer-reference/api-ros-2019-09-10-updatestack) 默认禁用替换（`ReplacementOption: Disabled`）。不支持更新的属性变更可能导致更新失败，回滚也可能失败。

- [替换更新](https://help.aliyun.com/zh/ros/user-guide/perform-a-replacement-update-for-a-stack-resource)设为 `ReplacementOption: Enabled` 后，ROS 优先尝试修改。替换会先删除旧资源再创建，物理 ID 会变化，需另行确认旧证书保护措施。

## 旧证书退役与保护

- [删除策略](https://help.aliyun.com/zh/ros/user-guide/resources)与 `Type`、`Properties` 平级。`Retain` 在移除资源或删栈时保留证书，`Delete` 会删除证书。见[移除资源步骤](https://help.aliyun.com/zh/ros/user-guide/remove-a-resource-from-a-stack)。
- [更改集](https://help.aliyun.com/zh/ros/user-guide/create-a-change-set)可预览删除和替换，资源是否支持更新需单独核对。[栈级删除保护](https://help.aliyun.com/zh/ros/user-guide/enable-deletion-protection)与资源删除策略分别检查。
- 复用旧名称需先删除旧证书，会造成证书缺失，名称也未必能立即复用。

部署时由服务端验证证书、私钥匹配和名称占用。自备 CSR 见[创建 SSL 证书](knowledge://clouds/aliyun/products/cas/ssl-certificate-create.md)。

## 控制台与 CLI 上传

将已有 SSL 证书上传至数字证书管理服务，可在[控制台导入](https://help.aliyun.com/zh/ssl-certificate/upload-an-ssl-certificate)，或用阿里云 CLI 调用 [UploadUserCertificate](https://help.aliyun.com/zh/ssl-certificate/developer-reference/api-cas-2020-04-07-uploadusercertificate)（`cas`，`2020-04-07`）。不要把私钥贴进对话、命令行或日志。

## 用命令上传本地 PEM 文件

先运行 `aliyun cas UploadUserCertificate --help` 确认本地 CLI 识别该接口。帮助列出的是 `--Cert`、`--Key` 等 API 参数。`-FILE` 是普通 RPC 模式读取本地文件的后缀，帮助中不单列。以 CLI 3.4.11 上传非国密证书为例：

```bash
aliyun cas UploadUserCertificate --secure \
  --Name my-cert \
  --Cert-FILE ./cert.pem \
  --Key-FILE ./private.key
```

- 国密双证书使用 `--SignCert-FILE`、`--SignPrivateKey-FILE`、`--EncryptCert-FILE`、`--EncryptPrivateKey-FILE` 替换上面的证书和私钥参数。
- 所有上传示例都只传私钥文件路径。命令替换、环境变量展开会把私钥正文放入进程参数，写在脚本中也一样。
- 该接口的私钥参数位于 URL 查询串，POST 也不改变参数位置。HTTPS 保护传输，仍须避免记录完整 URL、调试输出或用真实私钥做 `--dryrun`。

## CLI 报 unknown api 或 not a valid api

1. 用 `aliyun version` 确认本地 CLI 版本，用 `aliyun cas --help` 查看该版本内置的接口清单。确认拼写后，若清单缺少接口，先处理本地元数据问题。服务端文档有这个接口，并不保证旧 CLI 认识它。只加 `--version` 不会更新清单。
2. 优先按[原安装方式更新 CLI](https://help.aliyun.com/zh/cli/install-update-alibaba-cloud-cli)。Homebrew 安装用 `brew upgrade aliyun-cli`。其他安装方式从 3.3.5 起才支持 `aliyun upgrade`，更早版本用官方安装包重新安装。更新后重新确认正在使用的版本和命令路径。
3. 再次检查接口帮助，确认识别后使用上面的文件参数。不能升级或仍不识别时，改用控制台导入。不要用强制模式上传私钥。

指定 API 版本用 `--version 2020-04-07`，CLI 不识别 `--api-version`。[强制调用](https://help.aliyun.com/zh/cli/force-call-apis)要求 `--force` 配合 `--version`，但强制 RPC 不展开 `-FILE`，旧版还可能默认使用明文 HTTP。旧版的 `--force --help` 仍可能走本地帮助并报错，无法判定实际请求能否发出。

上传会写入证书，不用真实上传测试连通性。帮助成功只表示本地已识别接口，模拟端点收包也不能证明云端上传成功。以实际服务端响应和证书 ID 为准。
